"""Asynchronous High-Throughput Batch Logger.

Buffers audit logs (AccessLog, DnsQueryLog) in memory and flushes them in bulk
transactions via a background daemon thread, eliminating per-request disk I/O
and eliminating SQLite write-lock contention.
"""
from __future__ import annotations

import logging
import queue
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class AsyncBatchLogger:
    """Thread-safe batch logger with automatic periodic flushing."""

    def __init__(self, batch_size: int = 50, flush_interval: float = 1.0):
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self._queue: queue.Queue[Dict[str, Any]] = queue.Queue(maxsize=10000)
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._app = None
        self.total_logged = 0
        self.total_flushed = 0

    def init_app(self, app):
        """Bind Flask application and start background worker."""
        self._app = app
        if not self._running:
            self._running = True
            self._thread = threading.Thread(
                target=self._worker_loop,
                daemon=True,
                name="AsyncBatchLoggerWorker"
            )
            self._thread.start()
            logger.info("AsyncBatchLogger started (batch_size=%d, interval=%.1fs)", self.batch_size, self.flush_interval)

    def log_access(self, user_id: Optional[int], path: str, method: str, status_code: int, ip_address: Optional[str]):
        """Enqueue an HTTP access log non-blockingly."""
        self.total_logged += 1
        item = {
            "type": "access",
            "user_id": user_id,
            "path": path[:255] if path else "",
            "method": method[:10] if method else "GET",
            "status_code": status_code,
            "ip_address": ip_address[:45] if ip_address else None,
            "timestamp": datetime.utcnow(),
        }
        try:
            self._queue.put_nowait(item)
        except queue.Full:
            pass  # Avoid memory exhaustion under extreme DDoS

    def log_dns(self, client_ip: str, domain: str, verdict: str, rule_matched: Optional[str], response_ip: str):
        """Enqueue a DNS query log non-blockingly."""
        self.total_logged += 1
        item = {
            "type": "dns",
            "client_ip": client_ip[:45],
            "domain": domain[:255],
            "query_type": "A",
            "verdict": verdict[:20],
            "rule_matched": rule_matched[:120] if rule_matched else None,
            "response_ip": response_ip[:45],
            "timestamp": datetime.utcnow(),
        }
        try:
            self._queue.put_nowait(item)
        except queue.Full:
            pass

    def flush(self):
        """Force flush all buffered logs immediately."""
        items: List[Dict[str, Any]] = []
        while not self._queue.empty():
            try:
                items.append(self._queue.get_nowait())
            except queue.Empty:
                break
        if items and self._app:
            self._commit_batch(items)

    def _worker_loop(self):
        last_flush = time.time()
        buffer: List[Dict[str, Any]] = []

        while self._running:
            try:
                timeout = max(0.1, self.flush_interval - (time.time() - last_flush))
                item = self._queue.get(timeout=timeout)
                buffer.append(item)
            except queue.Empty:
                pass

            now = time.time()
            if len(buffer) >= self.batch_size or (buffer and (now - last_flush) >= self.flush_interval):
                self._commit_batch(buffer)
                buffer = []
                last_flush = now

    def _commit_batch(self, items: List[Dict[str, Any]]):
        if not items or not self._app:
            return
        with self._app.app_context():
            try:
                from app.extensions import db
                from app.models.campus_apps import DnsQueryLog
                from app.models.identity import AccessLog

                access_objs = []
                dns_objs = []
                for it in items:
                    t = it.get("type")
                    if t == "access":
                        access_objs.append(AccessLog(
                            user_id=it.get("user_id"),
                            path=it.get("path"),
                            method=it.get("method"),
                            status_code=it.get("status_code", 200),
                            ip_address=it.get("ip_address"),
                        ))
                    elif t == "dns":
                        dns_objs.append(DnsQueryLog(
                            client_ip=it.get("client_ip"),
                            domain=it.get("domain"),
                            query_type=it.get("query_type", "A"),
                            verdict=it.get("verdict", "ALLOWED"),
                            rule_matched=it.get("rule_matched"),
                            response_ip=it.get("response_ip"),
                            timestamp=it.get("timestamp"),
                        ))

                if access_objs:
                    db.session.bulk_save_objects(access_objs)
                if dns_objs:
                    db.session.bulk_save_objects(dns_objs)

                db.session.commit()
                self.total_flushed += len(items)
            except Exception as e:
                logger.warning("Async batch log commit error: %s", e)
                try:
                    from app.extensions import db
                    db.session.rollback()
                except Exception:
                    pass


# Global singleton
async_logger = AsyncBatchLogger()
