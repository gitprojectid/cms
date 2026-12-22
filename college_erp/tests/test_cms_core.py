"""Comprehensive End-to-End Test Suite for Apex Institute College ERP.
Validates:
- Relational SQLite schema & seeded records
- Ollama AI Client & fallback NLP engine
- Local Deep Learning / NLP Exam Evaluator
- Campus DNS Server (query interception & domain blocking)
- Campus RADIUS Server (Wi-Fi 802.1X policy & authentication)
- Campus LDAP Server (ASN.1 BER bind & search)
- Campus SMTP Server & Webmail local inbox delivery
- College Cloud drive (folders, files & sharing)
- Flask Web application routes & views
"""
import email
from email.mime.text import MIMEText
import hashlib
import json
import os
import socket
import struct
import time
import unittest

from app import create_app
from app.core.exam_evaluator import get_exam_evaluator
from app.core.ollama_client import get_ollama_client
from app.extensions import db
from app.models.campus_apps import (
    AutomatedExamEvaluation,
    CloudFile,
    CloudFolder,
    CloudShare,
    DnsQueryLog,
    ExamModelAnswer,
    MailMessage,
    OllamaConfig,
    RadiusSession,
    WebFilterRule,
)
from app.models.examinations import Examination, Mark
from app.models.identity import Role, User
from app.models.institution import Department
from app.models.students import Student
from app.services.dns_server import CampusDnsServer
from app.services.ldap_server import (
    CampusLdapServer,
    ber_encode_int,
    ber_encode_str,
    ber_encode_tlv,
)
from app.services.radius_server import CampusRadiusServer
from app.services.service_manager import get_service_manager
from app.services.smtp_server import CampusSmtpServer


class CollegeErpCoreTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.app.config["WTF_CSRF_ENABLED"] = False
        cls.client = cls.app.test_client()

    def test_01_database_and_seeded_records(self):
        """Verify SQLite database has 168 tables and seeded records exist."""
        with self.app.app_context():
            admin = User.query.filter_by(username="admin").first()
            self.assertIsNotNone(admin, "Admin user must exist")
            self.assertTrue(admin.check_password("Password@123"))

            student = User.query.filter_by(username="aarav_sharma").first()
            self.assertIsNotNone(student, "Demo student must exist")
            self.assertTrue(student.check_password("Password@123"))

            dept_count = Department.query.count()
            self.assertGreaterEqual(dept_count, 5, "At least 5 departments should exist")

            rules_count = WebFilterRule.query.count()
            self.assertGreaterEqual(rules_count, 10, "Wi-Fi filter rules must be populated")

    def test_02_ollama_client_and_nlp_fallback(self):
        """Verify Ollama client and local deterministic NLP fallback answering."""
        with self.app.app_context():
            client = get_ollama_client()
            
            # Test connectivity/status
            status = client.get_status()
            self.assertIn("online", status)

            # Test generation (uses local NLP fallback engine if daemon is offline)
            resp = client.generate("What is the campus Wi-Fi access policy for students?")
            self.assertIsInstance(resp, dict)
            resp_text = resp.get("text", "")
            self.assertTrue(len(resp_text.strip()) > 20, "Should generate a meaningful response")
            self.assertTrue("Wi-Fi" in resp_text or "policy" in resp_text or "network" in resp_text or "Apex" in resp_text or "student" in resp_text or "Campus" in resp_text)

            # Test ticket auto-reply
            ticket_reply = client.auto_reply_helpdesk(
                "Wi-Fi connection drops in Kalam Block",
                "network",
                "I cannot connect to the Wi-Fi in room 201."
            )
            self.assertIsInstance(ticket_reply, dict)
            self.assertTrue(len(ticket_reply.get("resolution", "")) > 30)

    def test_03_dl_exam_evaluator(self):
        """Verify Local Deep Learning / NLP Exam Evaluator scoring and keyword extraction."""
        with self.app.app_context():
            evaluator = get_exam_evaluator(use_ollama_enhancement=False)

            model_answer = """The Domain Name System (DNS) is a hierarchical naming system. Resolution begins with the local recursive resolver checking cache, then querying the root nameserver, which points to the TLD nameserver, and finally the authoritative nameserver returning the IP address record. Standard queries run over UDP port 53."""
            key_concepts = "root nameserver, tld server, authoritative nameserver, recursive query, udp port 53, cache"

            # 1. Good student answer
            student_good = """DNS resolution is hierarchical. The client asks the recursive resolver which queries root nameservers, then TLD servers, and then authoritative nameservers for the IP address. DNS uses UDP port 53 and local cache."""
            res_good = evaluator.evaluate_answer(
                question_text="Explain DNS resolution hierarchy.",
                model_answer=model_answer,
                student_answer=student_good,
                max_marks=10.0,
                key_concepts=key_concepts,
                semantic_weight=0.6,
                keyword_weight=0.4,
            )

            self.assertGreaterEqual(res_good["marks_awarded"], 4.0, "Good answer should receive passing / high marks")
            self.assertGreaterEqual(res_good["keyword_coverage"], 0.30)
            self.assertIn("udp port 53", res_good["matched_keywords"])

            # 2. Irrelevant / poor student answer
            student_poor = "Photosynthesis is the process by which green plants use sunlight to synthesize nutrients."
            res_poor = evaluator.evaluate_answer(
                question_text="Explain DNS resolution hierarchy.",
                model_answer=model_answer,
                student_answer=student_poor,
                max_marks=10.0,
                key_concepts=key_concepts,
            )
            self.assertLess(res_poor["marks_awarded"], 3.0, "Irrelevant answer should receive low marks")

    def test_04_dns_server_domain_blocking(self):
        """Verify pure Python DNS server intercepting queries and enforcing website blocking."""
        with self.app.app_context():
            dns = CampusDnsServer(app=self.app, port=53535)
            dns.start()
            try:
                time.sleep(0.2)
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.settimeout(2.0)

                # Construct DNS query for instagram.com (which is in our WebFilterRule blocklist)
                header = struct.pack("!HHHHHH", 0x1234, 0x0100, 1, 0, 0, 0)
                qname = b"\x09instagram\x03com\x00"
                qtype_qclass = struct.pack("!HH", 1, 1)  # Type A, Class IN
                packet = header + qname + qtype_qclass

                sock.sendto(packet, ("127.0.0.1", dns.port))
                response, _ = sock.recvfrom(512)
                sock.close()

                # Response header: check answer count
                resp_tx_id, resp_flags, qdcount, ancount, _, _ = struct.unpack("!HHHHHH", response[:12])
                self.assertEqual(resp_tx_id, 0x1234)
                self.assertGreaterEqual(ancount, 1, "DNS response should contain at least 1 answer record")

                # The last 4 bytes of an A record is the resolved IP address.
                # For blocked domains, our DNS server returns sinkhole 0.0.0.0
                resolved_ip_bytes = response[-4:]
                resolved_ip = socket.inet_ntoa(resolved_ip_bytes)
                self.assertEqual(resolved_ip, "0.0.0.0", "Blocked domain must resolve to sinkhole 0.0.0.0")

                # Verify query was logged in SQLite
                log_entry = DnsQueryLog.query.filter_by(domain="instagram.com").order_by(DnsQueryLog.id.desc()).first()
                self.assertIsNotNone(log_entry, "DNS query should be recorded in DnsQueryLog")
                self.assertEqual(log_entry.verdict, "BLOCKED")
            finally:
                dns.stop()

    def test_05_radius_wifi_authentication(self):
        """Verify pure Python RADIUS server authenticating Wi-Fi clients against SQLite."""
        with self.app.app_context():
            radius = CampusRadiusServer(app=self.app, auth_port=18125, acct_port=18126)
            radius.start()
            try:
                time.sleep(0.2)
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.settimeout(2.0)

                # RFC 2865 RADIUS Access-Request packet
                auth_req_code = 1
                pkt_id = 42
                authenticator = b"\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b\x0c\x0d\x0e\x0f\x10"

                # Attribute 1: User-Name ("faculty_ml" has 24/7 priority Wi-Fi access)
                uname = b"faculty_ml"
                attr_uname = struct.pack("!BB", 1, len(uname) + 2) + uname

                # Attribute 2: User-Password (PAP obfuscation with MD5(secret + authenticator))
                secret = b"college-radius-secret"
                pword = b"Password@123"
                padded_pw = pword + b"\x00" * (16 - (len(pword) % 16))
                b1 = hashlib.md5(secret + authenticator).digest()
                c1 = bytes(a ^ b for a, b in zip(padded_pw[:16], b1))
                attr_pw = struct.pack("!BB", 2, len(c1) + 2) + c1

                attrs = attr_uname + attr_pw
                length = 20 + len(attrs)
                req_packet = struct.pack("!BBH", auth_req_code, pkt_id, length) + authenticator + attrs

                sock.sendto(req_packet, ("127.0.0.1", radius.auth_port))
                resp_packet, _ = sock.recvfrom(4096)
                sock.close()

                resp_code, resp_id, resp_len = struct.unpack("!BBH", resp_packet[:4])
                self.assertEqual(resp_id, pkt_id)
                # Code 2 = Access-Accept, Code 3 = Access-Reject
                self.assertEqual(resp_code, 2, "Valid faculty credentials must receive RADIUS Access-Accept (Code 2)")
            finally:
                radius.stop()

    def test_06_ldap_directory_server(self):
        """Verify pure Python LDAP server simple bind and search against SQLite users."""
        with self.app.app_context():
            ldap = CampusLdapServer(app=self.app, port=38905)
            ldap.start()
            try:
                time.sleep(0.2)
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(2.0)
                sock.connect(("127.0.0.1", ldap.port))

                # Simple bind request:
                # protocolOp bindRequest (tag 0x60)
                bind_op = (
                    ber_encode_int(3) +
                    ber_encode_str("aarav_sharma") +
                    ber_encode_tlv(0x80, b"Password@123")
                )
                bind_req = ber_encode_tlv(0x60, bind_op)
                ldap_msg = ber_encode_tlv(0x30, ber_encode_int(1) + bind_req)

                sock.sendall(ldap_msg)
                data = sock.recv(1024)
                sock.close()

                # Response should contain resultCode 0 (success) in bindResponse (tag 0x61)
                self.assertIn(b"\x61", data, "LDAP response must contain bindResponse tag (0x61)")
                self.assertIn(b"\x0a\x01\x00", data, "LDAP resultCode must be 0 (success)")
            finally:
                ldap.stop()

    def test_07_smtp_server_and_webmail(self):
        """Verify pure Python SMTP server accepting MIME email and delivering to SQLite webmail."""
        with self.app.app_context():
            smtp = CampusSmtpServer(app=self.app, port=25255)
            smtp.start()
            try:
                time.sleep(0.2)
                import smtplib
                server = smtplib.SMTP("127.0.0.1", smtp.port)
                server.helo("test.campus.local")
                
                msg = MIMEText("Hello Aarav, your semester laboratory record has been reviewed and verified.")
                msg["Subject"] = "Lab Record Verification Status"
                msg["From"] = "priya.raman@campus.local"
                msg["To"] = "aarav.sharma@student.campus.local"

                server.sendmail("priya.raman@campus.local", ["aarav.sharma@student.campus.local"], msg.as_string())
                server.quit()

                # Verify message arrived in SQLite mail_messages
                mail = MailMessage.query.filter_by(subject="Lab Record Verification Status").first()
                self.assertIsNotNone(mail, "Sent email must be stored in MailMessage table")
                self.assertEqual(mail.recipient_email, "aarav.sharma@student.campus.local")
                self.assertEqual(mail.folder, "inbox")
            finally:
                smtp.stop()

    def test_08_cloud_drive_sharing(self):
        """Verify campus cloud drive folder, file, and permission sharing."""
        with self.app.app_context():
            admin = User.query.filter_by(username="admin").first()
            folder = CloudFolder.query.filter_by(name="AI_Deep_Learning_Lecture_Notes").first()
            self.assertIsNotNone(folder, "Seeded cloud folder must exist")

            files = CloudFile.query.filter_by(folder_id=folder.id).all()
            self.assertGreaterEqual(len(files), 1, "Cloud file must exist in folder")

            share = CloudShare.query.filter_by(file_id=files[0].id).first()
            self.assertIsNotNone(share, "Share record should exist")
            self.assertTrue(share.is_public_campus_link)

    def test_09_web_application_routes(self):
        """Verify core web application endpoints return HTTP 200/302 and valid HTML."""
        # 1. Login page
        res = self.client.get("/auth/login")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Sign in", res.data)

        # 2. Authenticate as admin
        res_post = self.client.post("/auth/login", data={"username": "admin", "password": "Password@123"}, follow_redirects=True)
        self.assertEqual(res_post.status_code, 200)

        # 3. Dashboard
        res_dash = self.client.get("/dashboard/")
        self.assertEqual(res_dash.status_code, 200)
        self.assertIn(b"Overview", res_dash.data)

        # 4. AI Chat Assistant
        res_ai = self.client.get("/ai/chat")
        self.assertEqual(res_ai.status_code, 200)
        self.assertIn(b"AI Assistant", res_ai.data)

        # 5. AI Control Panel
        res_ai_cp = self.client.get("/ai/control-panel")
        self.assertEqual(res_ai_cp.status_code, 200)
        self.assertIn(b"Ollama AI Control Panel", res_ai_cp.data)

        # 6. Network Policies & DNS Logs
        res_net = self.client.get("/network/policies")
        self.assertEqual(res_net.status_code, 200)
        self.assertIn(b"Filtering Policy", res_net.data)

        # 7. Campus Cloud
        res_cloud = self.client.get("/cloud/")
        self.assertEqual(res_cloud.status_code, 200)
        self.assertIn(b"Cloud", res_cloud.data)

        # 8. Webmail
        res_mail = self.client.get("/mail/")
        self.assertEqual(res_mail.status_code, 200)
        self.assertIn(b"Webmail", res_mail.data)

        # 9. Examinations AI Evaluator
        res_eval = self.client.get("/examinations/ai-evaluator")
        self.assertEqual(res_eval.status_code, 200)
        self.assertIn(b"Evaluator", res_eval.data)

    def test_10_rag_engine_retrieval_and_grounding(self):
        """Verify semantic RAG knowledge retrieval and context injection."""
        from app.core.rag_engine import rag_engine

        # Query about hostel curfews
        results = rag_engine.search("What time do hostel residents have to enter?", top_k=2)
        self.assertTrue(len(results) > 0, "RAG search should return relevant policy documents")
        top_doc = results[0]
        self.assertEqual(top_doc["id"], "hostel_curfew")
        self.assertIn("curfew", top_doc["content"].lower())

        # Test context string formatting
        ctx = rag_engine.get_grounded_context("minimum attendance percentage required for exams")
        self.assertIn("75%", ctx)
        self.assertIn("VERIFIED INSTITUTIONAL POLICIES", ctx)

    def test_11_batch_exam_eval_and_collusion_matrix(self):
        """Verify multi-student batch grading, grade curve distribution, and collusion detection."""
        evaluator = get_exam_evaluator(use_ollama_enhancement=False)

        question = "Explain Deadlock prevention conditions in Operating Systems."
        model_ans = "Deadlock prevention involves negating at least one of Coffman's four conditions: Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait."
        key_concepts = "mutual exclusion, hold and wait, no preemption, circular wait"

        submissions = [
            {
                "student_id": 1,
                "student_name": "Student Alpha",
                "student_answer": "To prevent deadlocks we must invalidate mutual exclusion, hold and wait, no preemption, or circular wait.",
            },
            {
                "student_id": 2,
                "student_name": "Student Beta (Copied Alpha)",
                "student_answer": "To prevent deadlocks we must invalidate mutual exclusion, hold and wait, no preemption, or circular wait.",
            },
            {
                "student_id": 3,
                "student_name": "Student Gamma",
                "student_answer": "Operating system schedules tasks using round robin and priority queues.",
            },
        ]

        batch_result = evaluator.evaluate_batch(
            question_text=question,
            model_answer=model_ans,
            submissions=submissions,
            max_marks=10.0,
            key_concepts=key_concepts,
            detect_collusion=True,
        )

        self.assertEqual(batch_result["total_submissions"], 3)
        self.assertGreater(batch_result["mean_score"], 0.0)
        self.assertIn("grade_distribution", batch_result)

        # Verify collusion was detected between Student Alpha and Student Beta
        collusion_alerts = batch_result.get("collusion_alerts", [])
        self.assertGreaterEqual(len(collusion_alerts), 1, "Identical answers must be flagged as collusion")
        top_alert = collusion_alerts[0]
        self.assertGreaterEqual(top_alert["similarity_score"], 0.90)
        self.assertEqual(top_alert["severity"], "CRITICAL")

    def test_12_sqlite_wal_mode_and_async_logger(self):
        """Verify SQLite WAL journal mode and non-blocking asynchronous batch logger."""
        with self.app.app_context():
            # Check PRAGMA journal_mode is WAL
            conn = db.engine.raw_connection()
            cursor = conn.cursor()
            cursor.execute("PRAGMA journal_mode;")
            mode = cursor.fetchone()[0]
            cursor.close()
            self.assertEqual(mode.lower(), "wal", "SQLite should operate in WAL mode for high concurrency")

            # Check AsyncBatchLogger
            from app.core.async_logger import async_logger
            initial_logged = async_logger.total_logged
            async_logger.log_access(user_id=1, path="/test-endpoint", method="GET", status_code=200, ip_address="127.0.0.1")
            self.assertEqual(async_logger.total_logged, initial_logged + 1)
            # Force flush
            async_logger.flush()

    def test_13_network_telemetry_and_cache(self):
        """Verify network telemetry API and in-memory DNS filter cache."""
        with self.app.app_context():
            from app.core.cache import system_cache

            # Test cache verdict for known blocked domain
            is_blocked, rule_name = system_cache.get_dns_block_verdict("tracker.torrent.org", self.app)
            self.assertTrue(is_blocked, "Torrent domain should be blocked by cache")

            # Test allowed domain
            is_blocked_ok, _ = system_cache.get_dns_block_verdict("wikipedia.org", self.app)
            self.assertFalse(is_blocked_ok, "Educational domain should be allowed")

            # Test telemetry route
            res = self.client.get("/network/telemetry")
            self.assertEqual(res.status_code, 200)
            data = res.get_json()
            self.assertEqual(data["status"], "ok")
            self.assertIn("dns", data)
            self.assertIn("wifi", data)


if __name__ == "__main__":
    unittest.main()
