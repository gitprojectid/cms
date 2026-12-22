"""Campus Service Manager.

Orchestrates the lifecycle of all built-in local background daemons:
- DNS Server (website blocking, domain resolution, logging)
- RADIUS Server (Wi-Fi 802.1X authentication, quota & access hours)
- LDAP Server (centralized directory & SSO)
- SMTP Server (local webmail routing & inbox delivery)
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from app.services.dns_server import get_dns_server
from app.services.ldap_server import get_ldap_server
from app.services.radius_server import get_radius_server
from app.services.smtp_server import get_smtp_server

logger = logging.getLogger(__name__)


class CampusServiceManager:
    """Coordinates all local campus networking and protocol services."""

    def __init__(self, app=None):
        self.app = app
        self.dns = get_dns_server(app=app)
        self.radius = get_radius_server(app=app)
        self.ldap = get_ldap_server(app=app)
        self.smtp = get_smtp_server(app=app)

    def start_all(self):
        """Start all network servers concurrently in background threads."""
        try:
            self.dns.start()
        except Exception as e:
            logger.error("Failed to start DNS: %s", e)

        try:
            self.radius.start()
        except Exception as e:
            logger.error("Failed to start RADIUS: %s", e)

        try:
            self.ldap.start()
        except Exception as e:
            logger.error("Failed to start LDAP: %s", e)

        try:
            self.smtp.start()
        except Exception as e:
            logger.error("Failed to start SMTP: %s", e)

    def stop_all(self):
        """Gracefully stop all network services."""
        self.dns.stop()
        self.radius.stop()
        self.ldap.stop()
        self.smtp.stop()

    def get_status(self) -> Dict[str, Any]:
        """Return runtime status, port bindings, and processed query counts."""
        return {
            "dns": {
                "running": self.dns._running,
                "port": self.dns.port,
                "protocol": "UDP",
                "queries_processed": self.dns.queries_processed,
                "queries_blocked": self.dns.queries_blocked,
            },
            "radius": {
                "running": self.radius._running,
                "auth_port": self.radius.auth_port,
                "acct_port": self.radius.acct_port,
                "protocol": "UDP",
                "auth_requests": self.radius.auth_requests,
                "auth_accepts": self.radius.auth_accepts,
                "auth_rejects": self.radius.auth_rejects,
            },
            "ldap": {
                "running": self.ldap._running,
                "port": self.ldap.port,
                "protocol": "TCP",
                "bind_count": self.ldap.bind_count,
                "search_count": self.ldap.search_count,
            },
            "smtp": {
                "running": self.smtp._running,
                "port": self.smtp.port,
                "protocol": "TCP",
                "messages_delivered": self.smtp.messages_delivered,
            },
        }


_manager_instance = None


def get_service_manager(app=None) -> CampusServiceManager:
    global _manager_instance
    if _manager_instance is None or (app and _manager_instance.app != app):
        _manager_instance = CampusServiceManager(app=app)
    return _manager_instance
