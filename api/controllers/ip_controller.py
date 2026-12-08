import os
import sqlite3
import threading
import time
from typing import Optional

from api.middleware.controllers.base_controller import response_data, has_any_authority
from api.middleware.logging_manager import logger
from flask import Blueprint, Response
from geoip2 import database

import config
from api.tools.common import enrich_country, cached
from api.tools.ip_index import geoip_index, rbl_index
from api.tools.network_tool import NetworkTool

routes = Blueprint("ip", __name__)

_thread_local = threading.local()
_mmdb_lock = threading.Lock()
_mmdb_readers: dict[str, tuple[float, database.Reader]] = {}
_indexes_ready = threading.Event()
_warming_in_progress = False


def _get_thread_conn() -> sqlite3.Connection:
    """Return a reusable per-thread read connection to app.sqlite."""
    conn = getattr(_thread_local, "conn", None)
    if conn is None:
        conn = sqlite3.connect(
            f"{config.DB_PATH}/app.sqlite", timeout=300, check_same_thread=False
        )
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.row_factory = sqlite3.Row
        _thread_local.conn = conn
    return conn


def _reset_thread_conn() -> None:
    """Close and clear the cached per-thread SQLite connection."""
    conn = getattr(_thread_local, "conn", None)
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
        _thread_local.conn = None


def _get_mmdb_reader(db_name: str):
    """Return a cached MaxMind reader, reloading if the .mmdb file changed."""
    db_file = f"{config.DB_PATH}/GeoLite2-{db_name}.mmdb"
    if not os.path.exists(db_file):
        return None
    mtime = os.path.getmtime(db_file)
    with _mmdb_lock:
        cached_entry = _mmdb_readers.get(db_name)
        if cached_entry and cached_entry[0] == mtime:
            return cached_entry[1]
        if cached_entry:
            try:
                cached_entry[1].close()
            except Exception:
                pass
        reader = database.Reader(db_file)
        _mmdb_readers[db_name] = (mtime, reader)
        return reader


def wait_for_indexes(timeout: Optional[float] = None) -> bool:
    """Block incoming requests while warm-up index construction is in progress."""
    if not _warming_in_progress or _indexes_ready.is_set():
        return True
    return _indexes_ready.wait(timeout=timeout)


def warm_indexes() -> None:
    """Preload MaxMind readers and PyTricia indexes using a temporary connection."""
    global _warming_in_progress
    _warming_in_progress = True
    _indexes_ready.clear()
    start_time = time.monotonic()
    logger.info("Starting IP index warm-up...")
    for db_name in ["ASN", "City"]:
        _get_mmdb_reader(db_name)
    conn = None
    try:
        conn = sqlite3.connect(
            f"{config.DB_PATH}/app.sqlite", timeout=300, check_same_thread=False
        )
        conn.row_factory = sqlite3.Row
        rbl_index.lookup(conn, "0.0.0.0")
        geoip_index.lookup(conn, "0.0.0.0")
    except Exception as exc:
        logger.warning(f"Failed to warm IP indexes: {exc}")
    finally:
        if conn is not None:
            conn.close()
        _indexes_ready.set()
        _warming_in_progress = False
        elapsed = time.monotonic() - start_time
        logger.info(f"IP index warm-up completed in {elapsed:.2f}s.")


def _fill_org(info: dict) -> dict:
    """
    Fills the organization information.

    Args:
        info (dict): The IP information dictionary.

    Returns:
        dict: The IP information dictionary with organization information filled.
    """
    org = info.get("organization") or {}
    geoip = info.get("location") or {}
    if geoip:
        org.update(
            {
                "asn_number": geoip.pop("ans_number", ""),
                "asn_name": geoip.pop("ans_description", ""),
                "asn_description": geoip.pop("ans_description", ""),
            }
        )
    else:
        geoip.pop("ans_number", None)
        geoip.pop("ans_description", None)
    info.update({"organization": org})


def _fill_geo(info: dict) -> dict:
    """
    Fills the GeoIP information.

    Args:
        info (dict): The IP information dictionary.

    Returns:
        dict: The IP information dictionary with GeoIP information filled.
    """
    geoip = {}
    ip = info["ip"]["address"]

    for db_name in ["ASN", "City"]:
        reader = _get_mmdb_reader(db_name)
        if reader is not None:
            try:
                if db_name == "ASN":
                    r_asn = reader.asn(ip)
                    info.setdefault("organization", {}).update(
                        {
                            "asn_number": r_asn.autonomous_system_number,
                            "asn_name": r_asn.autonomous_system_organization,
                            "asn_description": r_asn.autonomous_system_organization,
                        }
                    )
                elif db_name == "City":
                    r_city = reader.city(ip)
                    geoip.update(
                        {
                            "country_code": r_city.country.iso_code,
                            "country": r_city.country.name,
                            "region": (
                                r_city.subdivisions.most_specific.name
                                if r_city.subdivisions
                                else None
                            ),
                            "city": r_city.city.name,
                            "latitude": r_city.location.latitude,
                            "longitude": r_city.location.longitude,
                        }
                    )
            except Exception:
                pass
    try:
        if geoip.get("country_code", None) is None:
            row = geoip_index.lookup(_get_thread_conn(), ip)
            if row:
                geoip.update(row)
    except sqlite3.Error:
        _reset_thread_conn()
    except Exception:
        pass

    if geoip:
        info["ip"].update(
            {
                "version": geoip.pop("version", None),
                "broadcast": geoip.pop("broadcast", None),
                "network": geoip.pop("network", None),
                "prefix": geoip.pop("prefix", None),
            }
        )

        geoip.pop("source", None)

        enrich_country(geoip)
    info.update({"location": geoip})


def _build_ip_info(ip: str) -> dict:
    """
    Builds the IP information dictionary.

    Args:
        ip (str): The IP address to query.

    Returns:
        dict: The IP information dictionary.
    """
    ipd = {"address": ip}

    rep = {
        "reasons": [],
        "risk_score": 0,
        "trusted": False,
    }

    try:
        rep_data = rbl_index.lookup(_get_thread_conn(), ip)
        if rep_data:
            for r in rep_data:
                feed = r.get("feed", "")
                feed_type = r.get("feed_type", None)
                if "bypass" in feed_type:
                    rep["trusted"] = True
                    rep["reasons"].append(f"trust:{feed}")
                else:
                    rep["reasons"].append(f"rbl:{feed}")
                    rep["risk_score"] += r.get("risk_score", 0)
    except sqlite3.Error:
        _reset_thread_conn()
    except Exception:
        pass

    net_info = NetworkTool.extract_network_info(ip, prefix=32)
    ipd.update(net_info)

    return {
        "ip": ipd,
        "security": rep,
    }


@routes.route("/info/<ip>", methods=["GET"])
@has_any_authority(authorities=["superuser"], _internal=True)
@cached("i")
def ip_info(ip: str) -> Response:
    """
    Retrieves comprehensive GeoIP, ASN, and reputation data for a specific IP address.

    Args:
        ip (str): The IP address to query.
    Returns:
        Response: A Flask Response object containing the IP information.
    """
    info = _build_ip_info(ip)
    _fill_geo(info)
    _fill_org(info)
    headers = {
        "x-risk-score": info["security"]["risk_score"],
        "x-cache": "miss",
        "x-country-code": info.get("location", {}).get("country_code", ""),
        "x-trusted": info["security"]["trusted"],
    }
    return response_data(info, headers=headers)


@routes.route("/check/<ip>", methods=["GET"])
@has_any_authority(authorities=["superuser"], _internal=True)
@cached("c")
def ip_check(ip: str) -> Response:
    """
    Returns a summary risk assessment for the IP.

    Args:
        ip (str): The IP address to query.

    Returns:
        Response: A Flask Response object containing the IP information.
    """
    info = _build_ip_info(ip)
    security = info.get("security", {})
    risk_score = security.get("risk_score", 0)
    reasons = security.get("reasons", [])

    result = {"ip": ip, "risk_score": risk_score, "reasons": reasons}
    headers = {
        "x-risk-score": security.get("risk_score", 0),
        "x-cache": "miss",
        "x-trusted": info["security"]["trusted"],
    }
    return response_data(result, headers=headers)


@routes.route("/quick/<ip>", methods=["GET"])
@has_any_authority(authorities=["superuser"], _internal=True)
@cached("q")
def ip_quick(ip: str) -> Response:
    """
    Returns only the risk_score for quick decisions (e.g., firewall).

    Args:
        ip (str): The IP address to query.

    Returns:
        Response: A Flask Response object containing the IP information.
    """
    info = _build_ip_info(ip)
    security = info.get("security", {})
    result = {"risk_score": security.get("risk_score", 0)}
    headers = {
        "x-risk-score": security.get("risk_score", 0),
        "x-cache": "miss",
        "x-trusted": info["security"]["trusted"],
    }
    return response_data(result, headers=headers)
