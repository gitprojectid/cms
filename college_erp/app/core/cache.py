"""Thread-safe High-Performance In-Memory Cache with TTL & Tag Invalidation.

Caches expensive database lookups (WebFilterRules, permissions, configs, user roles)
to ensure microsecond response latencies for network daemons and HTTP endpoints.
"""
from __future__ import annotations

import logging
import re
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)


class CacheEntry:
    __slots__ = ("value", "expires_at", "tags")

    def __init__(self, value: Any, ttl: float, tags: Optional[Set[str]] = None):
        self.value = value
        self.expires_at = time.time() + ttl if ttl > 0 else float("inf")
        self.tags = tags or set()

    def is_expired(self) -> bool:
        return time.time() > self.expires_at


class SystemCache:
    """Production in-memory cache with thread safety, TTL, and tag-based flushing."""

    def __init__(self, default_ttl: float = 60.0):
        self.default_ttl = default_ttl
        self._store: Dict[str, CacheEntry] = {}
        self._tags_map: Dict[str, Set[str]] = {}
        self._lock = threading.RLock()

        # Precompiled DNS filter cache
        self._dns_rules_cached_at: float = 0.0
        self._dns_exact_blocks: Set[str] = set()
        self._dns_substring_blocks: List[Tuple[str, str]] = []  # (pattern, rule_name)

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return default
            if entry.is_expired():
                self._delete_key(key)
                return default
            return entry.value

    def set(self, key: str, value: Any, ttl: Optional[float] = None, tags: Optional[List[str]] = None):
        ttl_val = self.default_ttl if ttl is None else ttl
        tag_set = set(tags) if tags else set()
        with self._lock:
            entry = CacheEntry(value, ttl_val, tag_set)
            self._store[key] = entry
            for tag in tag_set:
                self._tags_map.setdefault(tag, set()).add(key)

    def get_or_set(self, key: str, factory: Callable[[], Any], ttl: Optional[float] = None, tags: Optional[List[str]] = None) -> Any:
        val = self.get(key)
        if val is not None:
            return val
        new_val = factory()
        self.set(key, new_val, ttl, tags)
        return new_val

    def invalidate(self, key: str):
        with self._lock:
            self._delete_key(key)

    def invalidate_tag(self, tag: str):
        with self._lock:
            keys = self._tags_map.pop(tag, set())
            for k in keys:
                self._store.pop(k, None)
            if tag == "dns_rules":
                self._dns_rules_cached_at = 0.0

    def clear(self):
        with self._lock:
            self._store.clear()
            self._tags_map.clear()
            self._dns_rules_cached_at = 0.0

    def _delete_key(self, key: str):
        entry = self._store.pop(key, None)
        if entry:
            for t in entry.tags:
                if t in self._tags_map:
                    self._tags_map[t].discard(key)

    # -------------------------------------------------------------------------
    # Specialized High-Speed DNS Policy Cache
    # -------------------------------------------------------------------------
    def get_dns_block_verdict(self, domain: str, app=None) -> Tuple[bool, Optional[str]]:
        """Instant sub-microsecond in-memory matching against active WebFilterRules."""
        now = time.time()
        with self._lock:
            # Refresh rule cache every 30 seconds
            if now - self._dns_rules_cached_at > 30.0:
                self._refresh_dns_rules(app)

            # 1. Exact match check (O(1))
            if domain in self._dns_exact_blocks:
                return True, f"Policy Blocked: {domain}"

            # 2. Substring & wildcard check
            for pat, rule_name in self._dns_substring_blocks:
                if pat in domain:
                    return True, rule_name

            return False, None

    def _refresh_dns_rules(self, app):
        exact: Set[str] = set()
        substrings: List[Tuple[str, str]] = []

        # Default fallback patterns
        defaults = [
            ("torrent", "Default Campus Policy: BitTorrent"),
            ("pirate", "Default Campus Policy: Piracy"),
            ("betting", "Default Campus Policy: Gambling"),
            ("gambling", "Default Campus Policy: Gambling"),
            ("adult", "Default Campus Policy: Adult Content"),
            ("porn", "Default Campus Policy: Adult Content"),
            ("tiktok.com", "Default Campus Policy: Restricted Social Media"),
            ("instagram.com", "Default Campus Policy: Restricted Social Media"),
        ]
        for p, r in defaults:
            substrings.append((p, r))

        if app:
            try:
                with app.app_context():
                    from app.models.campus_apps import WebFilterRule
                    rules = WebFilterRule.query.filter_by(is_active=True, is_deleted=False).all()
                    for r in rules:
                        pat = r.domain_pattern.lower().strip()
                        pat_clean = pat.replace("*.", "").replace("*", "")
                        if pat_clean:
                            substrings.append((pat_clean, r.name))
                        exact.add(pat)
            except Exception as e:
                logger.debug("Failed refreshing DNS rules from DB: %s", e)

        self._dns_exact_blocks = exact
        self._dns_substring_blocks = substrings
        self._dns_rules_cached_at = time.time()


# Global singleton
system_cache = SystemCache()
