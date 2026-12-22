"""Built-in Campus LDAP Server (RFC 4511).

Provides centralized directory services for campus workstations, single sign-on,
and third-party integrations. Authenticates against the local SQLite ERP User database
and serves directory queries for students, faculty, and administrative staff.
"""
from __future__ import annotations

import logging
import socket
import struct
import threading
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

DEFAULT_LDAP_PORT = 3890

# LDAP Protocol Tags (Application Specific)
TAG_BIND_REQUEST = 0x60
TAG_BIND_RESPONSE = 0x61
TAG_UNBIND_REQUEST = 0x42
TAG_SEARCH_REQUEST = 0x63
TAG_SEARCH_RES_ENTRY = 0x64
TAG_SEARCH_RES_DONE = 0x65

# LDAP Result Codes
RESULT_SUCCESS = 0
RESULT_INVALID_CREDENTIALS = 49
RESULT_NO_SUCH_OBJECT = 32


def ber_encode_len(length: int) -> bytes:
    if length < 128:
        return bytes([length])
    len_bytes = []
    while length > 0:
        len_bytes.insert(0, length & 0xFF)
        length >>= 8
    return bytes([0x80 | len(len_bytes)] + len_bytes)


def ber_encode_tlv(tag: int, val: bytes) -> bytes:
    return bytes([tag]) + ber_encode_len(len(val)) + val


def ber_encode_int(val: int) -> bytes:
    # 2's complement integer
    if val == 0:
        return ber_encode_tlv(0x02, b"\x00")
    b = []
    neg = val < 0
    if neg:
        val = (1 << (val.bit_length() + 8)) + val
    while val > 0:
        b.insert(0, val & 0xFF)
        val >>= 8
    if not neg and (b[0] & 0x80):
        b.insert(0, 0x00)
    return ber_encode_tlv(0x02, bytes(b))


def ber_encode_str(s: str) -> bytes:
    return ber_encode_tlv(0x04, s.encode("utf-8"))


def ber_decode_tlv(data: bytes, offset: int = 0) -> Tuple[int, bytes, int]:
    if offset >= len(data):
        return 0, b"", offset
    tag = data[offset]
    offset += 1
    len_byte = data[offset]
    offset += 1
    if len_byte < 128:
        length = len_byte
    else:
        num_bytes = len_byte & 0x7F
        length = int.from_bytes(data[offset: offset + num_bytes], "big")
        offset += num_bytes
    val = data[offset: offset + length]
    return tag, val, offset + length


class CampusLdapServer:
    """Threaded TCP LDAP server querying the ERP user directory."""

    def __init__(self, host: str = "0.0.0.0", port: int = DEFAULT_LDAP_PORT, app=None):
        self.host = host
        self.port = port
        self.app = app
        self._server_sock: Optional[socket.socket] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self.bind_count = 0
        self.search_count = 0

    def start(self):
        if self._running:
            return
        self._server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self._server_sock.bind((self.host, self.port))
        except OSError:
            self.port = 3891
            self._server_sock.bind((self.host, self.port))

        self._server_sock.listen(5)
        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True, name="CampusLDAP")
        self._thread.start()
        logger.info("Campus LDAP Server listening on %s:%d", self.host, self.port)

    def stop(self):
        self._running = False
        if self._server_sock:
            try:
                self._server_sock.close()
            except Exception:
                pass
        logger.info("Campus LDAP Server stopped")

    def _listen_loop(self):
        while self._running:
            try:
                conn, addr = self._server_sock.accept()
                t = threading.Thread(target=self._client_session, args=(conn, addr), daemon=True)
                t.start()
            except OSError:
                break
            except Exception as e:
                logger.debug("LDAP accept error: %s", e)

    def _client_session(self, conn: socket.socket, addr: Tuple[str, int]):
        conn.settimeout(60.0)
        authenticated_user = None

        while self._running:
            try:
                data = conn.recv(8192)
                if not data:
                    break

                # Parse LDAPMessage: SEQUENCE { messageID INTEGER, protocolOp CHOICE, ... }
                tag, seq_val, _ = ber_decode_tlv(data, 0)
                if tag != 0x30:
                    continue

                _, id_bytes, next_off = ber_decode_tlv(seq_val, 0)
                msg_id = int.from_bytes(id_bytes, "big") if id_bytes else 1

                op_tag, op_val, _ = ber_decode_tlv(seq_val, next_off)

                if op_tag == TAG_BIND_REQUEST:
                    self.bind_count += 1
                    resp = self._handle_bind(msg_id, op_val)
                    conn.sendall(resp)

                elif op_tag == TAG_SEARCH_REQUEST:
                    self.search_count += 1
                    responses = self._handle_search(msg_id, op_val)
                    for r in responses:
                        conn.sendall(r)

                elif op_tag == TAG_UNBIND_REQUEST:
                    break

            except socket.timeout:
                break
            except Exception as e:
                logger.debug("LDAP session error: %s", e)
                break

        try:
            conn.close()
        except Exception:
            pass

    def _handle_bind(self, msg_id: int, op_val: bytes) -> bytes:
        # bindRequest: version INTEGER, name LDAPDN, authentication CHOICE
        _, ver_bytes, off = ber_decode_tlv(op_val, 0)
        _, dn_bytes, off2 = ber_decode_tlv(op_val, off)
        bind_dn = dn_bytes.decode("utf-8", errors="ignore")
        auth_tag, pw_bytes, _ = ber_decode_tlv(op_val, off2)
        password = pw_bytes.decode("utf-8", errors="ignore")

        is_valid = self._verify_bind(bind_dn, password)
        result_code = RESULT_SUCCESS if is_valid else RESULT_INVALID_CREDENTIALS
        diag_msg = "Bind Successful" if is_valid else "Invalid Credentials"

        # bindResponse: resultCode ENUM, matchedDN LDAPDN, diagnosticMessage LDAPString
        res_body = (
            ber_encode_tlv(0x0A, bytes([result_code]))
            + ber_encode_str(bind_dn)
            + ber_encode_str(diag_msg)
        )
        protocol_op = ber_encode_tlv(TAG_BIND_RESPONSE, res_body)
        return ber_encode_tlv(0x30, ber_encode_int(msg_id) + protocol_op)

    def _handle_search(self, msg_id: int, op_val: bytes) -> List[bytes]:
        # searchRequest: baseObject, scope, deref, sizeLimit, timeLimit, typesOnly, filter, attributes
        _, base_bytes, off = ber_decode_tlv(op_val, 0)
        base_dn = base_bytes.decode("utf-8", errors="ignore")

        # Query directory entries from SQLite
        entries = self._query_directory(base_dn)
        responses = []

        for e in entries:
            # Entry: objectName, attributes SEQUENCE OF PartialAttribute
            attr_seqs = bytearray()
            for k, val in e["attributes"].items():
                val_set = ber_encode_tlv(0x31, ber_encode_str(str(val)))
                attr_seq = ber_encode_tlv(0x30, ber_encode_str(k) + val_set)
                attr_seqs += attr_seq

            entry_op = ber_encode_tlv(
                TAG_SEARCH_RES_ENTRY,
                ber_encode_str(e["dn"]) + ber_encode_tlv(0x30, bytes(attr_seqs)),
            )
            responses.append(ber_encode_tlv(0x30, ber_encode_int(msg_id) + entry_op))

        # searchResDone
        done_body = (
            ber_encode_tlv(0x0A, bytes([RESULT_SUCCESS]))
            + ber_encode_str("")
            + ber_encode_str("Search completed")
        )
        done_op = ber_encode_tlv(TAG_SEARCH_RES_DONE, done_body)
        responses.append(ber_encode_tlv(0x30, ber_encode_int(msg_id) + done_op))
        return responses

    def _verify_bind(self, bind_dn: str, password: str) -> bool:
        if not bind_dn and not password:
            return True  # Anonymous bind allowed
        username = bind_dn.split(",")[0].replace("uid=", "").replace("cn=", "").strip()

        if not self.app:
            return True

        with self.app.app_context():
            from app.models.identity import User
            user = User.query.filter(
                (User.username == username) | (User.email == username)
            ).filter_by(is_deleted=False).first()

            if user and user.is_active:
                return user.check_password(password)
        return False

    def _query_directory(self, base_dn: str) -> List[Dict[str, Any]]:
        entries = []
        if not self.app:
            return [
                {
                    "dn": "cn=admin,ou=staff,dc=campus,dc=local",
                    "attributes": {
                        "cn": "Campus Administrator",
                        "mail": "admin@campus.local",
                        "uid": "admin",
                        "department": "Information Technology",
                    },
                }
            ]

        with self.app.app_context():
            from app.models.identity import User
            users = User.query.filter_by(is_deleted=False, is_active=True).limit(50).all()
            for u in users:
                ou = "students" if any("student" in r for r in u.role_codes) else "staff"
                entries.append({
                    "dn": f"uid={u.username},ou={ou},dc=campus,dc=local",
                    "attributes": {
                        "uid": u.username,
                        "cn": u.full_name or u.username,
                        "mail": u.email or f"{u.username}@campus.local",
                        "telephoneNumber": u.phone or "N/A",
                        "title": ", ".join(u.role_codes) if u.role_codes else "Member",
                        "department": u.department.name if u.department else "General Administration",
                    },
                })
        return entries


_ldap_instance: Optional[CampusLdapServer] = None


def get_ldap_server(app=None) -> CampusLdapServer:
    global _ldap_instance
    if _ldap_instance is None:
        _ldap_instance = CampusLdapServer(app=app)
    return _ldap_instance
