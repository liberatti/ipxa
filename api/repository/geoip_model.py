from api.middleware.logging_manager import logger
from api.middleware.repository.sqlite3_dao import SQLite3DAO

import config


class GeoIpDao(SQLite3DAO):

    def __init__(self, auto_commit: bool = False):
        super().__init__(
            db_path=config.DB_PATH, table_name="geoip", auto_commit=auto_commit
        )

    def create_schema(self):
        """
        Creates the database table for GeoIP data if it doesn't already exist.
        """
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                ans_number INTEGER,
                ans_description TEXT,
                country_code TEXT,
                source TEXT,
                network TEXT,
                broadcast TEXT,
                version INTEGER,
                prefix INTEGER,
                geo_score INTEGER
            );
        """
        )
        self.ddl(
            f"CREATE INDEX IF NOT EXISTS idx_geoip_source ON {self.table_name} (source);"
        )
        self.ddl(f"DROP INDEX IF EXISTS idx_geoip_version_idx;")

    def delete_by_source(self, source: str) -> None:
        """
        Deletes all GeoIP records associated with a specific source.

        Args:
            source (str): The source name to delete.
        """
        try:
            query = f"DELETE from {self.table_name} where source = ?"
            return self._query(query, params=(source,), fetch=True)
        except Exception as e:
            logger.error(f"Error deleting GeoIP data for source {source}: {str(e)}")
            raise
