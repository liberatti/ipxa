from datetime import datetime, timezone
import json
from api.middleware.repository.sqlite3_dao import SQLite3DAO

import config


class FeedDao(SQLite3DAO):

    def __init__(self, auto_commit=True):
        super().__init__(
            db_path=config.DB_PATH, table_name="feed", auto_commit=auto_commit
        )

    def create_schema(self):
        """
        Creates the database table for feeds if it doesn't already exist.
        """
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                _id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                slug TEXT,
                provider TEXT,
                type TEXT,
                source TEXT,
                description TEXT,
                format TEXT,
                update_interval TEXT,
                updated_on TEXT,
                risk_score INTEGER,
                geo_score INTEGER,
                data_json TEXT,
                credentials_json TEXT
            );
        """
        )
        try:
            self.ddl(f"ALTER TABLE {self.table_name} ADD COLUMN geo_score INTEGER;")
        except Exception:
            pass
        try:
            self.ddl(f"ALTER TABLE {self.table_name} ADD COLUMN credentials_json TEXT;")
        except Exception:
            pass
        self.ddl(
            f"CREATE INDEX IF NOT EXISTS idx_feed_type ON {self.table_name} (type);"
        )
        self.ddl(
            f"CREATE UNIQUE INDEX IF NOT EXISTS idx_feed_slug ON {self.table_name} (slug);"
        )

    def from_dict(self, vo):
        """
        Converts a dictionary to a format suitable for database insertion,
        specifically handling datetime conversion for 'updated_on'.

        Args:
            vo (dict): The dictionary to convert.

        Returns:
            dict: The converted dictionary.
        """
        vo = dict(vo)
        if "_id" in vo:
            vo.pop("_id", None)
        vo["updated_on"] = datetime.now(timezone.utc).isoformat()
        if "data" in vo:
            data = vo.pop("data")
            if data is not None:
                vo["data_json"] = json.dumps(data, ensure_ascii=False)
            else:
                vo["data_json"] = None
        if "credentials" in vo:
            credentials = vo.pop("credentials")
            if credentials is not None:
                vo["credentials_json"] = json.dumps(credentials, ensure_ascii=False)
            else:
                vo["credentials_json"] = None

        valid_columns = {
            "name",
            "slug",
            "provider",
            "type",
            "source",
            "description",
            "format",
            "update_interval",
            "updated_on",
            "risk_score",
            "geo_score",
            "data_json",
            "credentials_json",
        }
        filtered = {k: v for k, v in vo.items() if k in valid_columns}
        return super().from_dict(filtered)

    def update_by_id(self, id: int, vo: dict):
        vo = self.from_dict(vo)
        return super().update_by_id(id, vo)

    def to_dict(self, row):
        """
        Converts a database row back to a dictionary, specifically handling
        datetime conversion for 'updated_on'.

        Args:
            row (dict): The database row to convert.

        Returns:
            dict: The converted dictionary.
        """
        if "updated_on" in row and row["updated_on"] is not None:
            if isinstance(row["updated_on"], str):
                try:
                    row.update(
                        {"updated_on": datetime.fromisoformat(row["updated_on"])}
                    )
                except Exception:
                    pass
        if "data_json" in row and row["data_json"] is not None:
            try:
                row.update({"data": json.loads(row.pop("data_json"))})
            except Exception:
                row["data"] = []
        if "credentials_json" in row:
            raw_creds = row.pop("credentials_json")
            if raw_creds is not None:
                try:
                    row["credentials"] = json.loads(raw_creds)
                except Exception:
                    row["credentials"] = {}
            else:
                row["credentials"] = {}

        provider = (row.get("provider") or "").lower()
        creds = row.get("credentials") or {}
        if provider == "ipinfo":
            row["credentials_configured"] = bool(creds.get("token") or config.IPINFO_TOKEN)
        elif provider == "maxmind":
            row["credentials_configured"] = bool(
                (creds.get("account_id") and creds.get("license_key"))
                or (config.MAXMIND_ACCOUNT_ID and config.MAXMIND_LICENSE_KEY)
            )
        elif "iblocklist" in provider:
            row["credentials_configured"] = bool(
                (creds.get("username") and creds.get("password"))
                or (config.IBLOCKLIST_USERNAME and config.IBLOCKLIST_PASSWORD)
            )
        else:
            row["credentials_configured"] = True

        return row

    def get_all_by_type(self, types=None, pagination=None, name=None) -> list[dict]:
        """
        Get all feeds by type with pagination and optional name filter.

        Args:
            types (list[str]): The types of feeds to retrieve.
            pagination (dict): The pagination parameters.
            name (str | None): Optional case-insensitive substring filter on feed name.

        Returns:
            list[dict]: The list of feeds.
        """
        if types is None:
            types = ["reputation", "bypass", "geo"]
        where_clauses = [f"type IN ({', '.join(['?'] * len(types))})"]
        params = list(types)

        if name and name.strip():
            where_clauses.append("LOWER(name) LIKE ?")
            params.append(f"%{name.strip().lower()}%")

        where_sql = " AND ".join(where_clauses)
        sql = (
            f"SELECT "
            f" _id, name, provider, slug, type, source, description, format, update_interval, updated_on, risk_score, geo_score, data_json, credentials_json"
            f" FROM {self.table_name} WHERE {where_sql}"
            f" ORDER BY _id DESC"
        )
        count_sql = f"SELECT COUNT(*) AS total FROM {self.table_name} WHERE {where_sql}"
        rows = []
        total = self._query(count_sql, params=params, fetch=True)[0]["total"]

        if pagination:
            page = pagination.get("page", 1)
            per_page = pagination.get("per_page", 10)
            offset = (page - 1) * per_page
            sql += f" LIMIT {per_page} OFFSET {offset}"
            pagination["total_elements"] = total
        else:
            pagination = {"total_elements": total, "page": 1, "per_page": total}

        rs = self._query(sql, params=params, fetch=True)
        if rs:
            rows = [self.to_dict(dict(row)) for row in rs]
        return {
            "metadata": pagination,
            "data": rows,
        }

    def get_by_name(self, name: str):
        """
        Retrieves a feed entry by its name or slug.

        Args:
            name (str): The name or slug of the feed.

        Returns:
            dict or None: The feed dictionary if found, None otherwise.
        """
        sql = f"SELECT * FROM {self.table_name} WHERE name = ? OR slug = ? LIMIT 1"
        rs = self._query(sql, params=(name, name), fetch=True)
        if rs and rs[0]:
            return self.to_dict(dict(rs[0]))
        return None
