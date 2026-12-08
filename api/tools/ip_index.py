import gc
import ipaddress
import sqlite3
import sys
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import pytricia

from api.middleware.logging_manager import logger


def _walk_radix(tree: pytricia.PyTricia, ip_str: str) -> List[Any]:
    """Return all values along the matching prefix chain for ip_str."""
    matches: List[Any] = []
    key = tree.get_key(ip_str)
    while key is not None:
        val = tree.get(key)
        if val is not None:
            matches.append(val)
        key = tree.parent(key)
    return matches


class _BaseRadixIndex:
    """Thread-safe lazy PyTricia index synchronized with SQLite via data_version."""

    table_name: str = ""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._v4: Optional[pytricia.PyTricia] = None
        self._v6: Optional[pytricia.PyTricia] = None
        self._data_version: Optional[int] = None
        self._table_sig: Optional[Tuple[int, int]] = None

    def _ensure_loaded(self, conn: sqlite3.Connection) -> None:
        """Reload the PyTricia trees if uninitialized or if the SQLite table changed."""
        cur_ver = conn.execute("PRAGMA data_version").fetchone()[0]
        if self._v4 is not None and cur_ver == self._data_version:
            return

        with self._lock:
            cur_ver = conn.execute("PRAGMA data_version").fetchone()[0]
            if self._v4 is not None and cur_ver == self._data_version:
                return

            sig = conn.execute(
                f"SELECT COUNT(*), COALESCE(MAX(rowid), 0) FROM {self.table_name}"
            ).fetchone()
            table_sig = (sig[0], sig[1])

            if self._v4 is not None and table_sig == self._table_sig:
                self._data_version = cur_ver
                return

            logger.info(f"Building {self.table_name} radix index...")
            start_time = time.monotonic()
            # Release previous trees before building replacements to avoid 2x peak memory.
            if self._v4 is not None or self._v6 is not None:
                self._v4 = None
                self._v6 = None
                gc.collect()

            prev_row_factory = conn.row_factory
            conn.row_factory = None
            try:
                v4, v6 = self._build_trees(conn)
            finally:
                conn.row_factory = prev_row_factory

            self._v4 = v4
            self._v6 = v6
            self._table_sig = table_sig
            self._data_version = cur_ver
            gc.collect()
            elapsed = time.monotonic() - start_time
            logger.info(
                f"Built {self.table_name} radix index "
                f"(v4={len(v4)}, v6={len(v6)}) in {elapsed:.2f}s"
            )

    def _build_trees(
        self, conn: sqlite3.Connection
    ) -> Tuple[pytricia.PyTricia, pytricia.PyTricia]:
        raise NotImplementedError

    def _select_tree(self, ip_str: str) -> Optional[pytricia.PyTricia]:
        version = ipaddress.ip_address(ip_str).version
        return self._v4 if version == 4 else self._v6


class RBLRadixIndex(_BaseRadixIndex):
    """Low-memory PyTricia index storing bitmask ints mapped to a feed catalog."""

    table_name = "rbl"

    def __init__(self) -> None:
        super().__init__()
        self._catalog: Tuple[Tuple[Any, Any, Any], ...] = ()

    def _build_trees(
        self, conn: sqlite3.Connection
    ) -> Tuple[pytricia.PyTricia, pytricia.PyTricia]:
        v4 = pytricia.PyTricia(32)
        v6 = pytricia.PyTricia(128)
        catalog: List[Tuple[Any, Any, Any]] = []
        catalog_map: Dict[Tuple[Any, Any, Any], int] = {}

        rows = conn.execute(
            "SELECT network, prefix, version, feed, feed_type, risk_score FROM rbl"
        )
        for network, prefix, version, feed, feed_type, risk_score in rows:
            if not network or prefix is None:
                continue
            key = (
                sys.intern(feed) if isinstance(feed, str) else feed,
                sys.intern(feed_type) if isinstance(feed_type, str) else feed_type,
                risk_score,
            )
            idx = catalog_map.get(key)
            if idx is None:
                idx = len(catalog)
                catalog_map[key] = idx
                catalog.append(key)

            cidr = f"{network}/{prefix}"
            tree = v4 if version == 4 else v6
            bit = 1 << idx
            existing = tree.get(cidr)
            tree[cidr] = bit if existing is None else (existing | bit)

        self._catalog = tuple(catalog)
        return v4, v6

    def lookup(self, conn: sqlite3.Connection, ip_str: str) -> List[Dict[str, Any]]:
        """Return all matching RBL entries for ip_str."""
        self._ensure_loaded(conn)
        tree = self._select_tree(ip_str)
        if tree is None:
            return []
        catalog = self._catalog
        results: List[Dict[str, Any]] = []
        for mask in _walk_radix(tree, ip_str):
            while mask:
                lsb = mask & -mask
                idx = lsb.bit_length() - 1
                feed, feed_type, risk_score = catalog[idx]
                results.append(
                    {
                        "feed": feed,
                        "feed_type": feed_type,
                        "risk_score": risk_score,
                    }
                )
                mask ^= lsb
        return results


class GeoIpRadixIndex(_BaseRadixIndex):
    """Low-memory PyTricia index storing bit-packed (geo_score, prefix, rowid) for GeoIP."""

    table_name = "geoip"

    def _build_trees(
        self, conn: sqlite3.Connection
    ) -> Tuple[pytricia.PyTricia, pytricia.PyTricia]:
        v4 = pytricia.PyTricia(32)
        v6 = pytricia.PyTricia(128)
        rows = conn.execute(
            "SELECT rowid, network, prefix, version, geo_score FROM geoip"
        )
        for rowid, network, prefix, version, geo_score in rows:
            if not network or prefix is None:
                continue
            cidr = f"{network}/{prefix}"
            tree = v4 if version == 4 else v6
            candidate = (
                (max(0, geo_score or 0) << 40)
                | ((prefix & 0xFF) << 32)
                | (rowid & 0xFFFFFFFF)
            )
            existing = tree.get(cidr)
            if existing is None or candidate > existing:
                tree[cidr] = candidate
        return v4, v6

    def lookup(
        self, conn: sqlite3.Connection, ip_str: str
    ) -> Optional[Dict[str, Any]]:
        """Find the highest-priority GeoIP record for ip_str using O(1) rowid fetch."""
        self._ensure_loaded(conn)
        tree = self._select_tree(ip_str)
        if tree is None:
            return None
        matches = _walk_radix(tree, ip_str)
        if not matches:
            return None
        best_rowid = max(matches) & 0xFFFFFFFF
        row = conn.execute(
            "SELECT ans_number, country_code, ans_description, source, "
            "network, broadcast, version, prefix, geo_score "
            "FROM geoip WHERE rowid = ?",
            (best_rowid,),
        ).fetchone()
        return dict(row) if row else None


rbl_index = RBLRadixIndex()
geoip_index = GeoIpRadixIndex()
