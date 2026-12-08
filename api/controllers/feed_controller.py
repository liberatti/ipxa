import sqlite3
import threading
from flask import Blueprint, request, Response
import config
from api.middleware.controllers.base_controller import (
    response_data,
    response_ok,
    get_pagination,
    response_error,
)
from api.middleware.controllers.base_controller import has_any_authority
from api.middleware.logging_manager import logger
from api.repository.feed_model import FeedDao
from api.repository.rbl_model import RBLDao
from api.tools.feed_tool import (
    update_feed,
    update_ip2asn,
    update_ipinfo,
    update_ipverse,
    update_maxmind,
)

from api.controllers.ip_controller import warm_indexes
from api.tasks import set_task_status, trigger_update_and_warm

routes = Blueprint("feed", __name__)


def _trigger_single_feed_sync_and_warm(feed: dict) -> None:
    """Run single-feed sync followed by index warm-up in a background thread."""
    set_task_status(updating=True)

    def _worker() -> None:
        try:
            _sync_feed(feed)
        except Exception as exc:
            logger.error(
                f"Feed sync failed for {feed.get('name') or feed.get('slug')}: {exc}"
            )
        finally:
            set_task_status(updating=False)

        try:
            warm_indexes()
        except Exception as exc:
            logger.error(f"Index warm-up failed after feed sync: {exc}")
            set_task_status(warming=False)

    threading.Thread(target=_worker, daemon=True).start()


def _sync_feed(feed: dict) -> None:
    """Triggers immediate sync for newly saved or updated feeds."""
    provider = (feed.get("provider") or "").lower()
    creds = feed.get("credentials") or {}
    if provider == "ipinfo":
        token = creds.get("token") or config.IPINFO_TOKEN
        if not token:
            raise ValueError("IPInfo token not configured")
        update_ipinfo(token, feed)
    elif provider == "maxmind":
        account_id = creds.get("account_id") or config.MAXMIND_ACCOUNT_ID
        license_key = creds.get("license_key") or config.MAXMIND_LICENSE_KEY
        if not (account_id and license_key):
            raise ValueError("MaxMind credentials not configured")
        update_maxmind(account_id, license_key)
    elif provider == "ipverse":
        update_ipverse(feed)
    elif provider == "iptoasn":
        update_ip2asn(feed)
    elif feed.get("format") != "custom":
        update_feed(feed)


@routes.route("", methods=["GET"])
@has_any_authority(authorities=["superuser"], _internal=True)
def get_all() -> Response:
    """
    Retrieves all feed entries, filtered by reputation and bypass types,
    with pagination.

    Returns:
        Response: A Flask Response object containing the list of feeds
        or an error message.
    """
    types = ["reputation", "bypass", "geo"]
    if "type" in request.args:
        types = [request.args.get("type")]
    name = request.args.get("name")

    with FeedDao() as dao:
        return response_data(
            dao.get_all_by_type(types=types, pagination=get_pagination(), name=name)
        )


@routes.route("/export", methods=["GET"])
@has_any_authority(authorities=["superuser"], _internal=True)
def export_feeds() -> Response:
    """Exports all configured feeds as JSON, including open credentials."""
    strip_fields = {"_id", "credentials_configured", "updated_on"}
    with FeedDao() as dao:
        feeds = dao.get_all().get("data", [])
    exported = [
        {k: v for k, v in feed.items() if k not in strip_fields}
        for feed in feeds
    ]
    logger.info(f"Exported {len(exported)} feed(s).")
    return response_data({"feeds": exported})


@routes.route("/import", methods=["POST"])
@has_any_authority(authorities=["superuser"], _internal=True)
def import_feeds() -> Response:
    """Imports feeds from JSON, creating new entries or updating existing ones by slug/name."""
    payload = request.get_json(silent=True)
    if isinstance(payload, dict):
        feeds = payload.get("feeds")
    elif isinstance(payload, list):
        feeds = payload
    else:
        feeds = None

    if not isinstance(feeds, list) or len(feeds) == 0:
        return response_error("Invalid import payload: expected a non-empty list of feeds.")

    strip_fields = {"_id", "credentials_configured", "updated_on"}
    created = 0
    updated = 0
    logger.info(f"Starting import of {len(feeds)} feed(s).")

    try:
        with FeedDao(auto_commit=True) as dao:
            for item in feeds:
                if not isinstance(item, dict):
                    return response_error("Invalid feed entry in import payload.")
                slug = item.get("slug")
                name = item.get("name")
                if not slug and not name:
                    return response_error("Each feed entry must include a name or slug.")

                clean_item = {k: v for k, v in item.items() if k not in strip_fields}
                existing = (dao.get_by_name(slug) if slug else None) or (
                    dao.get_by_name(name) if name else None
                )
                if existing:
                    dao.update_by_id(existing["_id"], clean_item)
                    updated += 1
                    logger.info(f"Feed updated during import: {name or slug}")
                else:
                    dao.persist(clean_item)
                    created += 1
                    logger.info(f"Feed created during import: {name or slug}")
    except Exception as e:
        logger.error(f"Failed to import feeds: {e}")
        return response_error(f"Failed to import feeds: {e}")

    logger.info(
        f"Feed import completed: created={created}, updated={updated}, total={created + updated}."
    )
    trigger_update_and_warm(override_existing=True)
    return response_data(
        {"created": created, "updated": updated, "total": created + updated}
    )


@routes.route("/<string:name>", methods=["GET"])
@has_any_authority(authorities=["superuser"], _internal=True)
def get_by_name(name: str) -> Response:
    """
    Retrieves a feed by name or slug and returns it in plain text format (txt),
    with metadata attributes commented with '#' and the feed IP/CIDR contents.

    Args:
        name (str): The name or slug of the feed.

    Returns:
        Response: Plain text response containing feed metadata comments and content.
    """
    with FeedDao() as dao:
        feed = dao.get_by_name(name)

    if not feed:
        return Response("Feed not found", status=404, mimetype="text/plain")

    lines = []
    attributes = [
        "name",
        "slug",
        "provider",
        "type",
        "format",
        "source",
        "update_interval",
        "updated_on",
        "risk_score",
        "geo_score",
        "description",
    ]
    for attr in attributes:
        val = feed.get(attr)
        if val is not None and val != "":
            lines.append(f"# {attr}: {val}")

    data = feed.get("data")
    if data:
        if isinstance(data, list):
            for item in data:
                lines.append(str(item))
        elif isinstance(data, str):
            lines.extend(data.splitlines())
    else:
        with RBLDao() as rbl_dao:
            rs = rbl_dao._query(
                "SELECT network, prefix FROM rbl WHERE feed = ? ORDER BY network",
                params=(feed.get("name"),),
                fetch=True,
            )
            if rs:
                for r in rs:
                    lines.append(f"{r['network']}/{r['prefix']}")

    return Response("\n".join(lines) + "\n", mimetype="text/plain")


@routes.route("", methods=["POST"])
@has_any_authority(authorities=["superuser"], _internal=True)
def save() -> Response:
    """
    Creates and persists a new feed entry from the request JSON.

    Returns:
        Response: A Flask Response object containing the created feed
        or an error message.
    """
    feed = request.json
    try:
        with FeedDao(auto_commit=True) as dao:
            if dao.persist(feed):
                _trigger_single_feed_sync_and_warm(feed)
                return response_ok("Record created")
    except sqlite3.IntegrityError as e:
        if "UNIQUE constraint failed: feed.slug" in str(e):
            return response_error("A feed with this slug already exists.")
        if "UNIQUE constraint failed: feed.name" in str(e):
            return response_error("A feed with this name already exists.")
        return response_error(f"Database constraint error: {e}")
    except Exception as e:
        return response_error(f"Failed to create feed: {e}")
    return response_error("Record not created")


@routes.route("/<int:id>", methods=["PUT"])
@has_any_authority(authorities=["superuser"], _internal=True)
def update(id: int) -> Response:
    """
    Updates an existing feed entry identified by ID with the provided
    request JSON.

    Args:
        id (int): The ID of the feed to update.

    Returns:
        Response: A Flask Response object containing the updated feed
        or an error message.
    """
    feed = request.json
    try:
        with FeedDao(auto_commit=True) as dao:
            dao.update_by_id(id, feed)
        _trigger_single_feed_sync_and_warm(feed)
        return response_ok("Record updated")
    except sqlite3.IntegrityError as e:
        if "UNIQUE constraint failed: feed.slug" in str(e):
            return response_error("A feed with this slug already exists.")
        if "UNIQUE constraint failed: feed.name" in str(e):
            return response_error("A feed with this name already exists.")
        return response_error(f"Database constraint error: {e}")
    except Exception as e:
        return response_error(f"Failed to update feed: {e}")


@routes.route("/<int:id>/sync", methods=["POST"])
@has_any_authority(authorities=["superuser"], _internal=True)
def sync_now(id: int) -> Response:
    """Synchronizes an existing feed entry immediately."""
    try:
        with FeedDao(auto_commit=True) as dao:
            feed = dao.get_by_id(id)
            if not feed:
                return response_error("Feed not found")
            _sync_feed(feed)
            dao.update_by_id(id, feed)
        return response_ok("Feed synchronized")
    except Exception as e:
        return response_error(f"Failed to sync feed: {e}")


@routes.route("/<int:id>", methods=["DELETE"])
@has_any_authority(authorities=["superuser"], _internal=True)
def remove(id: int) -> Response:
    """
    Removes a feed entry identified by ID.

    Args:
        id (int): The ID of the feed to remove.

    Returns:
        Response: A Flask Response object indicating the result of
        the deletion or an error message.
    """
    feed_name = None
    with FeedDao(auto_commit=True) as dao:
        feed = dao.get_by_id(id)
        if feed:
            feed_name = feed.get("name")
            dao.delete_by_id(id)

    if feed_name:
        try:
            with RBLDao(auto_commit=True) as rbl_dao:
                rbl_dao.delete_by_feed_name(feed_name)
        except Exception:
            pass

    return response_data(True)
