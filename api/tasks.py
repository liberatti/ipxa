import json
import os
import threading
import traceback
from datetime import timedelta, datetime
import bcrypt

from api.middleware.logging_manager import logger

import config
from api.repository.feed_model import FeedDao
from api.repository.geoip_model import GeoIpDao
from api.repository.rbl_model import RBLDao
from api.repository.oauth_model import UserDao
from api.tools import feed_tool

INTERVALS = {
    "hourly": timedelta(hours=1),
    "daily": timedelta(days=1),
}

_status_lock = threading.Lock()
_sync_lock = threading.Lock()


def _status_file_path() -> str:
    return os.path.join(config.DB_PATH, "task_status.json")


def get_task_status() -> dict:
    """Return current background update and warm-up status."""
    with _status_lock:
        path = _status_file_path()
        if not os.path.exists(path):
            return {"updating": False, "warming": False, "running": False}
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            updating = bool(data.get("updating", False))
            warming = bool(data.get("warming", False))
            return {
                "updating": updating,
                "warming": warming,
                "running": updating or warming,
            }
        except Exception:
            return {"updating": False, "warming": False, "running": False}


def set_task_status(updating: bool | None = None, warming: bool | None = None) -> None:
    """Persist current update/warm-up flags atomically for cross-worker visibility."""
    with _status_lock:
        os.makedirs(config.DB_PATH, exist_ok=True)
        path = _status_file_path()
        current = {"updating": False, "warming": False}
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    current["updating"] = bool(loaded.get("updating", False))
                    current["warming"] = bool(loaded.get("warming", False))
            except Exception:
                pass
        if updating is not None:
            current["updating"] = updating
        if warming is not None:
            current["warming"] = warming
        tmp_path = f"{path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(current, f)
        os.replace(tmp_path, path)


def reset_task_status() -> None:
    """Clear stale task status flags on server startup."""
    set_task_status(updating=False, warming=False)


def trigger_update_and_warm(override_existing: bool = True) -> bool:
    """Start feed update and index warm-up in a background thread if not already running."""
    if not _sync_lock.acquire(blocking=False):
        return False

    set_task_status(updating=True)

    def _worker() -> None:
        from api.controllers.ip_controller import warm_indexes

        try:
            update_task(override_existing=override_existing)
            warm_indexes()
        except Exception as exc:
            logger.error(f"Background update/warm failed: {exc}")
            set_task_status(updating=False, warming=False)
        finally:
            _sync_lock.release()

    threading.Thread(target=_worker, daemon=True).start()
    return True


def __should_update(feed):
    """
    Checks if a feed should be updated based on its update interval and last update time.

    Args:
        feed (dict): The feed dictionary containing 'update_interval' and 'updated_on'.

    Returns:
        bool: True if the feed should be updated, False otherwise.
    """
    if "embedded" in feed.get("format", ""):
        return False
    update_type = feed.get("update_interval", "hourly")
    updated_on = feed.get("updated_on")
    if not updated_on:
        return True

    if isinstance(updated_on, str):
        try:
            updated_on = datetime.fromisoformat(updated_on)
        except Exception:
            try:
                from email.utils import parsedate_to_datetime

                updated_on = parsedate_to_datetime(updated_on)
            except Exception:
                return True

    if not isinstance(updated_on, datetime):
        return True

    now = datetime.now(config.TZ)
    if updated_on.tzinfo is None and now.tzinfo is not None:
        now = datetime.now()
    elif updated_on.tzinfo is not None and now.tzinfo is None:
        updated_on = updated_on.replace(tzinfo=None)

    interval = INTERVALS.get(update_type, timedelta(hours=1))
    return now - updated_on >= interval


def install_task():
    """
    Performs initial setup tasks, including creating the database schema,
    initializing feeds and other repositories.
    """
    os.makedirs(config.DB_PATH, exist_ok=True)
    with UserDao() as dao:
        dao.create_schema()
    with FeedDao() as dao:
        dao.create_schema()
        for c in sorted(os.listdir(config.APP_BASE + "/config")):
            if not c.startswith("feed-") or not c.endswith(".json"):
                continue
            with open(config.APP_BASE + "/config/" + c) as f:
                feed = json.load(f)
                logger.info(f"Install feed {feed['provider']} : {feed['name']}")
                dao.persist(feed)

    with RBLDao() as dao:
        dao.create_schema()

    with GeoIpDao() as dao:
        dao.create_schema()
    logger.info("Database created")


def update_task(override_existing=False):
    """
    Updates all feeds that are due for an update based on their intervals.

    Args:
        override_existing (bool): If True, updates all feeds regardless of their update interval.
    """
    set_task_status(updating=True)
    logger.info(f"Update task started with override = {override_existing}")
    try:
        _run_update_task(override_existing)
    finally:
        set_task_status(updating=False)


def _run_update_task(override_existing=False):
    with UserDao() as dao:
        secure_password = bcrypt.hashpw(
            config.ADMIN_PASSWORD.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")
        user = dao.get_by_email(config.ADMIN_EMAIL)
        if not user:
            dao.persist(
                {
                    "name": "Administrator",
                    "email": config.ADMIN_EMAIL,
                    "password": secure_password,
                    "role": "superuser",
                }
            )
        else:
            if not bcrypt.checkpw(
                config.ADMIN_PASSWORD.encode("utf-8"), user["password"].encode("utf-8")
            ):
                user["password"] = secure_password
                dao.update_by_id(user["_id"], user)

    with FeedDao() as fdao:
        config_dir = os.path.join(config.APP_BASE, "config")
        existing_feeds = fdao.get_all().get("data", [])
        existing_slugs = {f.get("slug") for f in existing_feeds if f.get("slug")}

        if os.path.isdir(config_dir):
            for filename in sorted(os.listdir(config_dir)):
                if filename.endswith(".json") and filename.startswith("feed-"):
                    file_path = os.path.join(config_dir, filename)
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            feed_data = json.load(f)
                            slug = feed_data.get("slug") or feed_data.get("name")
                            if slug and slug not in existing_slugs:
                                logger.info(
                                    f"Install feed {feed_data.get('provider')} : {feed_data.get('name')}"
                                )
                                fdao.persist(feed_data)
                                existing_slugs.add(slug)
                    except Exception as e:
                        logger.error(f"Failed to load feed config {filename}: %s", e)

        feeds = fdao.get_all()["data"]
        for feed in feeds:
            if override_existing or __should_update(feed):
                try:
                    provider = feed.get("provider")
                    # logger.info(f"Processing feed {provider} : {feed['name']}")
                    match provider:
                        case "ipverse":
                            feed_tool.update_ipverse(feed)
                        case "iptoasn":
                            feed_tool.update_ip2asn(feed)
                        case "ipinfo":
                            creds = feed.get("credentials") or {}
                            ipinfo_token = creds.get("token") or config.IPINFO_TOKEN
                            if ipinfo_token:
                                feed_tool.update_ipinfo(ipinfo_token, feed)
                            else:
                                logger.warning("ipinfo token not provided")
                        case "maxmind":
                            creds = feed.get("credentials") or {}
                            mm_account = creds.get("account_id") or config.MAXMIND_ACCOUNT_ID
                            mm_license = creds.get("license_key") or config.MAXMIND_LICENSE_KEY
                            if mm_account and mm_license:
                                feed_tool.update_maxmind(
                                    mm_account,
                                    mm_license,
                                )
                            else:
                                logger.warning("MaxMind credentials not provided")
                        case None:
                            logger.warning("Provider not supported")
                        case _:
                            feed_tool.update_feed(feed)
                    feed["updated_on"] = datetime.now(config.TZ)
                    fdao.update_by_id(feed["_id"], feed)
                except Exception as e:
                    logger.error(f"Failed to load {feed['name']}: %s", e)
                    logger.error(traceback.format_exc())
    logger.info("Database updated")
