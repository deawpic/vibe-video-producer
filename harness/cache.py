# -*- coding: utf-8 -*-
"""Tier-0 Dual-Layer Caching & Fault Resilience Middleware for vibe-video-producer.

Architecture:
- L1: In-Memory LRU Cache with threading.RLock() (<0.2ms latency)
- L2: SQLite Compressed Disk Cache with WAL mode and zlib Level 6 compression (<2.0ms latency)
- First-Run Auto-Initialization Gate: automatically creates cache/vibe_video_cache.db
- Grounding Whitelist Oracle table for verified documentary facts/sources
- Exponential Backoff with Jitter for HTTP 429 & transient media/TTS API failures
- Speed/Latency Probe Cap: max 3 live external requests
"""

import collections
import hashlib
import json
import logging
import random
import sqlite3
import threading
import time
import zlib
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Set, TypeVar

logger = logging.getLogger("VibeVideoHarness.DualLayerCache")

MAX_LATENCY_PROBE_REQUESTS: int = 3
T = TypeVar("T")


def backoff_retry(
    fn: Callable[[], T],
    max_attempts: int = 3,
    base_delay_sec: float = 1.0,
    max_delay_sec: float = 12.0,
    retry_on: tuple[type[BaseException], ...] = (Exception,),
) -> T:
    """Execute `fn` with exponential backoff + jitter (handles HTTP 429 and transient errors)."""
    last_exc: Optional[BaseException] = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except retry_on as exc:
            last_exc = exc
            if attempt >= max_attempts:
                break
            delay = min(max_delay_sec, base_delay_sec * (2 ** (attempt - 1)))
            jitter = random.uniform(0.0, delay * 0.35)
            sleep_sec = delay + jitter
            logger.warning(
                "Attempt %d/%d failed (%s). Backing off %.2fs...",
                attempt,
                max_attempts,
                exc,
                sleep_sec,
            )
            time.sleep(sleep_sec)
    assert last_exc is not None
    raise last_exc


class DualLayerCache:
    """Production Dual-Layer Cache: L1 (LRU RAM) -> L2 (SQLite WAL + zlib) -> External API."""

    def __init__(
        self,
        db_path: Optional[Path] = None,
        l1_capacity: int = 1000,
        compression_level: int = 6,
    ):
        self.db_path = db_path or (Path.cwd() / "cache" / "vibe_video_cache.db")
        self.l1_capacity = l1_capacity
        self.compression_level = compression_level

        self._l1: collections.OrderedDict[str, Any] = collections.OrderedDict()
        self._l1_lock = threading.RLock()
        self._stats = {
            "l1_hits": 0,
            "l2_hits": 0,
            "misses": 0,
            "writes": 0,
        }
        self.ensure_init()

    def ensure_init(self) -> None:
        """First-Run Cache Auto-Creation Gate: sets up SQLite WAL mode and tables."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(self.db_path), timeout=10.0) as conn:
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA synchronous = NORMAL;")
            conn.execute("PRAGMA busy_timeout = 10000;")
            conn.execute("PRAGMA temp_store = MEMORY;")
            conn.execute("PRAGMA auto_vacuum = FULL;")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS mcp_cache (
                    cache_key TEXT PRIMARY KEY,
                    tag TEXT,
                    query_raw TEXT,
                    payload_compressed BLOB,
                    created_at REAL,
                    expires_at REAL,
                    hit_count INTEGER DEFAULT 0
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_cache_tag ON mcp_cache(tag);")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS verified_grounding_oracle (
                    identifier TEXT PRIMARY KEY,
                    source TEXT,
                    verified_at REAL
                );
                """
            )
            conn.commit()

    @staticmethod
    def generate_cache_key(provider: str, tool_name: str, args: Dict[str, Any]) -> str:
        """Generate deterministic SHA-256 cache key from sorted arguments."""
        normalized_args = json.dumps(args, sort_keys=True, ensure_ascii=False)
        composite = f"{provider}:{tool_name}:{normalized_args}"
        return hashlib.sha256(composite.encode("utf-8")).hexdigest()

    def get(self, cache_key: str) -> Optional[Any]:
        """Retrieve item from L1 RAM or L2 SQLite compressed disk cache."""
        with self._l1_lock:
            if cache_key in self._l1:
                self._l1.move_to_end(cache_key)
                self._stats["l1_hits"] += 1
                return self._l1[cache_key]

        now = time.time()
        with sqlite3.connect(str(self.db_path), timeout=5.0) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT payload_compressed, expires_at FROM mcp_cache WHERE cache_key = ?",
                (cache_key,),
            )
            row = cursor.fetchone()
            if row:
                compressed_blob, expires_at = row
                if expires_at is None or expires_at > now:
                    cursor.execute(
                        "UPDATE mcp_cache SET hit_count = hit_count + 1 WHERE cache_key = ?",
                        (cache_key,),
                    )
                    conn.commit()
                    decompressed = zlib.decompress(compressed_blob).decode("utf-8")
                    data = json.loads(decompressed)

                    with self._l1_lock:
                        self._l1[cache_key] = data
                        if len(self._l1) > self.l1_capacity:
                            self._l1.popitem(last=False)

                    self._stats["l2_hits"] += 1
                    return data
                cursor.execute("DELETE FROM mcp_cache WHERE cache_key = ?", (cache_key,))
                conn.commit()

        self._stats["misses"] += 1
        return None

    def set(
        self,
        cache_key: str,
        data: Any,
        tag: str = "default",
        query_raw: str = "",
        ttl_seconds: Optional[float] = None,
    ) -> None:
        """Store item in both L1 and L2 with zlib compression."""
        serialized = json.dumps(data, ensure_ascii=False)
        compressed = zlib.compress(serialized.encode("utf-8"), level=self.compression_level)
        now = time.time()
        expires_at = (now + ttl_seconds) if ttl_seconds else None

        with self._l1_lock:
            self._l1[cache_key] = data
            if len(self._l1) > self.l1_capacity:
                self._l1.popitem(last=False)

        with sqlite3.connect(str(self.db_path), timeout=5.0) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO mcp_cache
                (cache_key, tag, query_raw, payload_compressed, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (cache_key, tag, query_raw, compressed, now, expires_at),
            )
            conn.commit()
        self._stats["writes"] += 1

    def purge_tag(self, tag: str) -> int:
        """Purge cached entries by domain tag."""
        with sqlite3.connect(str(self.db_path), timeout=5.0) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM mcp_cache WHERE tag = ?", (tag,))
            deleted = cursor.rowcount
            conn.commit()
        with self._l1_lock:
            self._l1.clear()
        return deleted

    def add_verified_identifier(self, identifier: str, source: str) -> None:
        """Register a ground-truth verified source/citation identifier."""
        now = time.time()
        with sqlite3.connect(str(self.db_path), timeout=5.0) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO verified_grounding_oracle (identifier, source, verified_at) VALUES (?, ?, ?)",
                (identifier.strip(), source.strip(), now),
            )
            conn.commit()

    def get_all_verified_identifiers(self) -> Set[str]:
        """Return set of all verified ground-truth identifiers."""
        with sqlite3.connect(str(self.db_path), timeout=5.0) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT identifier FROM verified_grounding_oracle")
            return {row[0] for row in cursor.fetchall()}

    def get_stats(self) -> Dict[str, Any]:
        """Return cache telemetry summary."""
        total = self._stats["l1_hits"] + self._stats["l2_hits"] + self._stats["misses"]
        hit_ratio = (self._stats["l1_hits"] + self._stats["l2_hits"]) / total if total > 0 else 0.0
        return {
            **self._stats,
            "total_requests": total,
            "hit_ratio": round(hit_ratio, 4),
            "l1_items": len(self._l1),
            "db_path": str(self.db_path),
        }
