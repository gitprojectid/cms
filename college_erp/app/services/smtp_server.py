"""Built-in Campus SMTP Mail Server (RFC 5321).

Provides local mail routing and delivery for student and faculty webmail accounts.
Accepts SMTP mail delivery on TCP port 2525 (and configurable 25), parses MIME messages,
and stores them directly into the SQLite MailMessage and MailAttachment tables.
"""
from __future__ import annotations

import email
import email.policy
import logging
import re
import socket
import threading
from datetime import datetime
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

DEFAULT_SMTP_PORT = 2525


class CampusSmtpServer:
    """Threaded TCP SMTP server routing mail directly into SQLite."""

    def __init__(self, host: str = "0.0.0.0", port: int = DEFAULT_SMTP_PORT, app=None):
        self.host = host
        self.port = port
        self.app = app
        self._server_sock: Optional[socket.socket] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self.messages_delivered = 0

    def start(self):
        if self._running:
            return
        self._server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self._server_sock.bind((self.host, self.port))
        except OSError:
            self.port = 2526
            self._server_sock.bind((self.host, self.port))

        self._server_sock.listen(5)
        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True, name="CampusSMTP")
        self._thread.start()
        logger.info("Campus SMTP Server listening on %s:%d", self.host, self.port)

    def stop(self):
        self._running = False
        if self._server_sock:
            try:
                self._server_sock.close()
            except Exception:
                pass
        logger.info("Campus SMTP Server stopped")

    def _listen_loop(self):
        while self._running:
            try:
                conn, addr = self._server_sock.accept()
                t = threading.Thread(target=self._session_loop, args=(conn, addr), daemon=True)
                t.start()
            except OSError:
                break
            except Exception as e:
                logger.debug("SMTP accept error: %s", e)

    def _session_loop(self, conn: socket.socket, addr: Tuple[str, int]):
        conn.settimeout(60.0)
        try:
            conn.sendall(b"220 campus.local College Local Mail Server ESMTP Ready\r\n")
            mail_from = ""
            rcpt_to = []
            data_mode = False
            data_buffer = []

            while self._running:
                line = self._readline(conn)
                if line is None:
                    break

                if data_mode:
                    if line == ".":
                        # End of message DATA
                        raw_email = "\r\n".join(data_buffer)
                        msg_id = self._deliver_email(mail_from, rcpt_to, raw_email)
                        conn.sendall(f"250 2.0.0 Ok: queued as msg-{msg_id}\r\n".encode("utf-8"))
                        self.messages_delivered += 1
                        data_mode = False
                        data_buffer = []
                        mail_from = ""
                        rcpt_to = []
                    else:
                        # Unescape dot-stuffing
                        if line.startswith(".."):
                            line = line[1:]
                        data_buffer.append(line)
                    continue

                cmd_line = line.strip()
                if not cmd_line:
                    continue
                cmd_upper = cmd_line.upper()

                if cmd_upper.startswith("HELO") or cmd_upper.startswith("EHLO"):
                    conn.sendall(b"250-campus.local\r\n250-8BITMIME\r\n250-SIZE 25000000\r\n250 OK\r\n")
                elif cmd_upper.startswith("MAIL FROM:"):
                    m = re.search(r"<(.+?)>", cmd_line)
                    mail_from = m.group(1).strip() if m else cmd_line.split(":", 1)[1].strip()
                    conn.sendall(b"250 2.1.0 Sender Ok\r\n")
                elif cmd_upper.startswith("RCPT TO:"):
                    m = re.search(r"<(.+?)>", cmd_line)
                    recipient = m.group(1).strip() if m else cmd_line.split(":", 1)[1].strip()
                    rcpt_to.append(recipient)
                    conn.sendall(b"250 2.1.5 Recipient Ok\r\n")
                elif cmd_upper == "DATA":
                    if not rcpt_to:
                        conn.sendall(b"503 5.5.1 Error: need RCPT command\r\n")
                    else:
                        data_mode = True
                        data_buffer = []
                        conn.sendall(b"354 Start mail input; end with <CRLF>.<CRLF>\r\n")
                elif cmd_upper == "RSET":
                    mail_from = ""
                    rcpt_to = []
                    data_mode = False
                    data_buffer = []
                    conn.sendall(b"250 2.0.0 Reset state\r\n")
                elif cmd_upper == "NOOP":
                    conn.sendall(b"250 2.0.0 OK\r\n")
                elif cmd_upper == "QUIT":
                    conn.sendall(b"221 2.0.0 Bye\r\n")
                    break
                else:
                    conn.sendall(b"500 5.5.1 Command unrecognized\r\n")

        except Exception as e:
            logger.debug("SMTP session exception: %s", e)
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _readline(self, conn: socket.socket) -> Optional[str]:
        buf = bytearray()
        while True:
            b = conn.recv(1)
            if not b:
                return None
            if b == b"\n":
                return buf.decode("utf-8", errors="ignore").rstrip("\r")
            buf += b

    def _deliver_email(self, mail_from: str, rcpt_to: list[str], raw_content: str) -> int:
        """Parse RFC 822 email and commit MailMessage to database."""
        parsed = email.message_from_string(raw_content, policy=email.policy.default)
        subject = parsed.get("Subject", "(No Subject)")
        sender = parsed.get("From", mail_from)
        message_id = parsed.get("Message-ID", f"<{int(datetime.utcnow().timestamp())}@campus.local>")

        # Extract body
        body_text = ""
        body_html = ""
        if parsed.is_multipart():
            for part in parsed.walk():
                ctype = part.get_content_type()
                if ctype == "text/plain":
                    body_text = part.get_content()
                elif ctype == "text/html":
                    body_html = part.get_content()
        else:
            body_text = parsed.get_content()

        if not self.app:
            return 1

        with self.app.app_context():
            from app.extensions import db
            from app.models.campus_apps import MailMessage
            saved_id = 1
            for recipient in rcpt_to:
                msg = MailMessage(
                    sender_email=sender,
                    sender_name=sender.split("<")[0].strip() if "<" in sender else sender,
                    recipient_email=recipient,
                    subject=subject,
                    body_text=body_text or raw_content,
                    body_html=body_html or "",
                    folder="inbox",
                    is_read=False,
                    is_starred=False,
                    is_internal_campus=True,
                    message_id_header=message_id,
                )
                db.session.add(msg)
                db.session.flush()
                saved_id = msg.id

            try:
                db.session.commit()
            except Exception:
                db.session.rollback()

            return saved_id


_smtp_instance: Optional[CampusSmtpServer] = None


def get_smtp_server(app=None) -> CampusSmtpServer:
    global _smtp_instance
    if _smtp_instance is None:
        _smtp_instance = CampusSmtpServer(app=app)
    return _smtp_instance
