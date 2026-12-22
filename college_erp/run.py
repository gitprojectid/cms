#!/usr/bin/env python3
"""Entrypoint runner for Apex Institute of Technology & Science College ERP.

Usage:
    python run.py                   # Run web ERP + all network daemons (DNS, RADIUS, LDAP, SMTP)
    python run.py web               # Run only the Flask web application
    python run.py daemons           # Run only the network protocol daemons
    python run.py init-db           # Create database tables in college_erp.db
    python run.py seed              # Seed comprehensive institutional dataset
    python run.py status            # Display live status of database and services
"""
import argparse
import logging
import os
import signal
import sys
import time

from app import create_app
from app.extensions import db
from app.services.service_manager import get_service_manager

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s in %(name)s: %(message)s",
)
logger = logging.getLogger("college_erp.runner")


def print_banner():
    banner = """
================================================================================
   APEX INSTITUTE OF TECHNOLOGY & SCIENCE - ENTERPRISE ERP & NETWORK OS
================================================================================
  * Institutional Web Portal : http://127.0.0.1:5000
  * Campus DNS Daemon        : UDP 5353 (Website blocking & query logging)
  * Campus RADIUS Server     : UDP 18120/18121 (Wi-Fi 802.1X policy auth)
  * Campus LDAP Server       : TCP 3890 (RFC 4511 directory bind & search)
  * Campus SMTP Webmail      : TCP 2525 (MIME mail inbox routing)
  * Local Ollama Assistant   : http://localhost:11434 (With NLP fallback)
  * DL / NLP Exam Evaluator  : Local TF-IDF + Cosine + Keyword concept model
  * Database Engine          : SQLite college_erp.db (168 relational tables)
================================================================================
    """
    print(banner)


def cmd_init_db(app):
    print("[*] Creating all database tables in SQLite college_erp.db...")
    with app.app_context():
        db.create_all()
    print("[+] All database tables initialized successfully.")


def cmd_seed(app):
    print("[*] Running institutional master seed...")
    import seed
    seed.run_seed()


def cmd_status(app):
    with app.app_context():
        mgr = get_service_manager(app=app)
        status = mgr.get_status()
        from app.models.identity import User
        from app.models.students import Student
        from app.models.campus_apps import WebFilterRule

        user_count = User.query.count()
        student_count = Student.query.count()
        rule_count = WebFilterRule.query.count()

        print("\n--- Institutional ERP Status ---")
        print(f"  Database Users    : {user_count}")
        print(f"  Active Students   : {student_count}")
        print(f"  Wi-Fi Block Rules : {rule_count}")
        print("\n--- Campus Protocol Services ---")
        for svc_name, svc_info in status.items():
            run_str = "ACTIVE" if svc_info.get("running") else "STOPPED"
            print(f"  {svc_name.upper():<8} [{run_str}] on port {svc_info.get('port') or svc_info.get('auth_port')} ({svc_info.get('protocol')})")
        print()


def cmd_daemons(app):
    print("[*] Starting campus protocol daemons...")
    mgr = get_service_manager(app=app)
    mgr.start_all()
    print("[+] Daemons running. Press Ctrl+C to stop.")

    def handle_exit(sig, frame):
        print("\n[*] Stopping services...")
        mgr.stop_all()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_exit)
    signal.signal(signal.SIGTERM, handle_exit)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        handle_exit(None, None)


def cmd_run_all(app, host="127.0.0.1", port=5000, debug=False):
    print_banner()
    with app.app_context():
        db.create_all()

    # Start network daemons
    print("[*] Starting built-in campus background daemons...")
    mgr = get_service_manager(app=app)
    mgr.start_all()

    def handle_exit(sig, frame):
        print("\n[*] Stopping campus daemons gracefully...")
        mgr.stop_all()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_exit)
    signal.signal(signal.SIGTERM, handle_exit)

    print(f"[*] Starting College ERP Web Application on http://{host}:{port} ...")
    try:
        app.run(host=host, port=port, debug=debug, use_reloader=False)
    finally:
        mgr.stop_all()


def main():
    parser = argparse.ArgumentParser(description="Apex Institute College ERP Runner")
    parser.add_argument(
        "action",
        nargs="?",
        default="run",
        choices=["run", "web", "daemons", "init-db", "seed", "status"],
        help="Action to execute",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Web host binding")
    parser.add_argument("--port", type=int, default=5000, help="Web port binding")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")

    args = parser.parse_args()
    app = create_app()

    if args.action == "init-db":
        cmd_init_db(app)
    elif args.action == "seed":
        cmd_seed(app)
    elif args.action == "status":
        cmd_status(app)
    elif args.action == "daemons":
        cmd_daemons(app)
    elif args.action == "web":
        print_banner()
        app.run(host=args.host, port=args.port, debug=args.debug)
    else:  # run
        cmd_run_all(app, host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
