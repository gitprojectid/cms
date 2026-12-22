"""Built-in Campus DNS Server with In-Memory Cache & Non-Blocking Async Logging.

Listens on UDP port 5353 (and configurable 53) to intercept DNS queries.
Resolves local institutional services (.campus.local) and enforces
campus web filter blocking policies (social, adult, piracy, gaming, etc.)
using microsecond in-memory Trie caching and asynchronous audit logging.
"""
from __future__ import annotations

import collections
import logging
import socket
import struct
import threading
import time
from datetime import datetime
from typing import Any, Deque, Dict, Optional, Tuple

from app.core.async_logger import async_logger
from app.core.cache import system_cache

logger = logging.getLogger(__name__)

DEFAULT_DNS_PORT = 5353
CAMPUS_LOCAL_IP = "127.0.0.1"


class CampusDnsServer:
    """High-throughput threaded UDP DNS server with in-memory policy blocking."""

    def __init__(self, host: str = "0.0.0.0", port: int = DEFAULT_DNS_PORT, app=None):
        self.host = host
        self.port = port
        self.app = app
        self._sock: Optional[socket.socket] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None

        # Live telemetry metrics
        self.start_time = time.time()
        self.queries_processed = 0
        self.queries_blocked = 0
        self.recent_queries: Deque[Tuple[float, str, str]] = collections.deque(maxlen=1000)
        self.domain_frequency: Dict[str, int] = collections.defaultdict(int)

    def start(self):
        """Start the DNS server in a background daemon thread."""
        if self._running:
            return
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self._sock.bind((self.host, self.port))
        except OSError:
            # Fallback to alternate port if 5353 is busy
            self.port = 5354
            self._sock.bind((self.host, self.port))

        self._running = True
        self.start_time = time.time()
        self._thread = threading.Thread(target=self._serve_loop, daemon=True, name="CampusDNS")
        self._thread.start()
        logger.info("Campus DNS Server listening on %s:%d (Optimized In-Memory Engine)", self.host, self.port)

    def stop(self):
        """Stop the DNS server."""
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
        logger.info("Campus DNS Server stopped")

    def get_metrics(self) -> Dict[str, Any]:
        """Return real-time operational telemetry for administrative dashboards."""
        now = time.time()
        uptime = max(1.0, now - self.start_time)
        qps = round(self.queries_processed / uptime, 2)
        block_rate = round((self.queries_blocked / max(1, self.queries_processed)) * 100, 1)

        # Top 5 most active domains
        top_domains = sorted(self.domain_frequency.items(), key=lambda x: x[1], reverse=True)[:5]

        return {
            "uptime_seconds": int(uptime),
            "port": self.port,
            "queries_processed": self.queries_processed,
            "queries_blocked": self.queries_blocked,
            "queries_per_second": qps,
            "block_rate_percentage": block_rate,
            "top_domains": [{"domain": d, "count": c} for d, c in top_domains],
        }

    def _serve_loop(self):
        while self._running:
            try:
                data, addr = self._sock.recvfrom(1024)
                if not data:
                    continue
                self._handle_query(data, addr)
            except OSError:
                break
            except Exception as e:
                logger.debug("DNS query handling error: %s", e)

    def _handle_query(self, data: bytes, addr: Tuple[str, int]):
        self.queries_processed += 1
        client_ip = addr[0]

        # Parse basic DNS Header
        if len(data) < 12:
            return
        tx_id, flags, qdcount, ancount, nscount, arcount = struct.unpack("!HHHHHH", data[:12])

        # Parse question section
        domain_parts = []
        idx = 12
        while idx < len(data):
            length = data[idx]
            if length == 0:
                idx += 1
                break
            domain_parts.append(data[idx + 1: idx + 1 + length].decode("latin1", errors="ignore"))
            idx += 1 + length

        domain = ".".join(domain_parts).lower()
        if idx + 4 > len(data):
            return
        qtype, qclass = struct.unpack("!HH", data[idx: idx + 4])
        idx += 4

        self.domain_frequency[domain] += 1
        self.recent_queries.append((time.time(), domain, client_ip))

        # Check Policy: Local Override / Block / Allow using high-speed in-memory cache
        verdict = "ALLOWED"
        rule_name = None
        response_ip = "192.168.1.1"

        if domain.endswith(".campus.local") or domain in {"campus.local", "college.edu", "localhost"}:
            verdict = "LOCAL_OVERRIDE"
            response_ip = CAMPUS_LOCAL_IP
        else:
            is_blocked, matched_rule = system_cache.get_dns_block_verdict(domain, self.app)
            if is_blocked:
                verdict = "BLOCKED"
                rule_name = matched_rule
                response_ip = "0.0.0.0"
                self.queries_blocked += 1

        # Non-blocking asynchronous log dispatch
        async_logger.log_dns(client_ip, domain, verdict, rule_name, response_ip)

        # Build Response Packet (A record)
        # Flags: Standard query response, No error (sinkhole 0.0.0.0 for blocked)
        res_flags = 0x8180
        an_count = 1

        header = struct.pack("!HHHHHH", tx_id, res_flags, 1, an_count, 0, 0)
        question = data[12:idx]

        response = header + question
        if an_count > 0:
            # Answer: Pointer to domain name (0xc00c), Type A (1), Class IN (1), TTL (60s), Data length (4), IP
            ip_bytes = socket.inet_aton(response_ip)
            answer = struct.pack("!HHHLH", 0xC00C, 1, 1, 60, 4) + ip_bytes
            response += answer

        try:
            self._sock.sendto(response, addr)
        except Exception:
            pass


_dns_instance: Optional[CampusDnsServer] = None


def get_dns_server(app=None) -> CampusDnsServer:
    global _dns_instance
    if _dns_instance is None:
        _dns_instance = CampusDnsServer(app=app)
    return _dns_instance
