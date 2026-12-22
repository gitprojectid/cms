"""Central reporting engine with PDF / Excel / CSV export and filters."""
from datetime import date

from flask import Blueprint, render_template, request
from sqlalchemy import func

from app.core.rbac import login_required, permission_required
from app.core.services import attendance_summary
from app.core.utils import export_csv, export_excel, export_pdf
from app.extensions import db
from app.models.academics import Attendance, Employee, Timetable
from app.models.examinations import Result
from app.models.finance import Invoice, Payment
from app.models.hostel import HostelAllocation, HostelRoom
from app.models.infrastructure import Laboratory, LaboratoryEquipment
from app.models.institution import Course, Department, Subject
from app.models.library import LibraryTransaction
from app.models.network import NetworkDevice
from app.models.placement import PlacementApplication
from app.models.research import Publication
from app.models.students import Student, StudentAdmission

bp = Blueprint("reports", __name__, url_prefix="/reports")


def _flat(rows, columns):
    class Row:
        pass
    out = []
    for r in rows:
        obj = Row()
        for c in columns:
            value = r
            for part in c.split("."):
                value = getattr(value, part, None) if value is not None else None
            setattr(obj, c.replace(".", "_"), value)
        out.append(obj)
    return out, [c.replace(".", "_") for c in columns]


REPORTS = {
    "admissions": {"title": "Admission report", "group": "Admissions",
                   "columns": ["application_number", "applicant_name", "category", "status"],
                   "headers": ["Application", "Applicant", "Category", "Status"],
                   "query": lambda f: StudentAdmission.query.filter_by(is_deleted=False).all()},
    "student_strength": {"title": "Student strength", "group": "Students",
                         "columns": ["admission_number", "full_name", "department.name", "current_semester", "lifecycle_status"],
                         "headers": ["Admission no", "Name", "Department", "Semester", "Status"],
                         "query": lambda f: Student.active().all()},
    "department_report": {"title": "Department report", "group": "Institution",
                          "columns": ["code", "name", "email"],
                          "headers": ["Code", "Name", "Email"],
                          "query": lambda f: Department.active().all()},
    "attendance": {"title": "Attendance report", "group": "Academics",
                   "columns": ["attendance_date", "student.full_name", "subject.code", "status", "method"],
                   "headers": ["Date", "Student", "Subject", "Status", "Method"],
                   "query": lambda f: Attendance.query.filter_by(is_deleted=False).limit(2000).all()},
    "faculty_workload": {"title": "Faculty workload", "group": "Faculty",
                         "columns": ["employee_id", "full_name", "designation", "max_weekly_hours"],
                         "headers": ["Employee ID", "Name", "Designation", "Max weekly hours"],
                         "query": lambda f: Employee.active().filter_by(is_teaching=True).all()},
    "examination_results": {"title": "Examination results", "group": "Examinations",
                            "columns": ["student.full_name", "subject.code", "total_marks", "grade", "is_pass"],
                            "headers": ["Student", "Subject", "Total", "Grade", "Pass"],
                            "query": lambda f: Result.query.filter_by(is_deleted=False).limit(2000).all()},
    "fee_collection": {"title": "Fee collection", "group": "Finance",
                       "columns": ["receipt_number", "student.full_name", "amount", "method", "paid_on"],
                       "headers": ["Receipt", "Student", "Amount", "Method", "Paid on"],
                       "query": lambda f: Payment.query.filter_by(is_deleted=False, status="success").all()},
    "outstanding_fees": {"title": "Outstanding fees", "group": "Finance",
                         "columns": ["invoice_number", "student.full_name", "amount", "paid_amount", "status"],
                         "headers": ["Invoice", "Student", "Amount", "Paid", "Status"],
                         "query": lambda f: Invoice.query.filter(Invoice.is_deleted.is_(False),
                                                                 Invoice.status.in_(["unpaid", "partial", "overdue"])).all()},
    "hostel_occupancy": {"title": "Hostel occupancy", "group": "Hostel",
                         "columns": ["block.name", "room_number", "capacity", "occupied_beds"],
                         "headers": ["Block", "Room", "Capacity", "Occupied"],
                         "query": lambda f: HostelRoom.query.filter_by(is_deleted=False).all()},
    "library_utilization": {"title": "Library utilization", "group": "Library",
                            "columns": ["book.title", "issue_date", "due_date", "return_date", "status"],
                            "headers": ["Book", "Issued", "Due", "Returned", "Status"],
                            "query": lambda f: LibraryTransaction.query.filter_by(is_deleted=False).limit(2000).all()},
    "laboratory_utilization": {"title": "Laboratory utilization", "group": "Laboratories",
                               "columns": ["code", "name", "lab_type", "capacity"],
                               "headers": ["Code", "Name", "Type", "Capacity"],
                               "query": lambda f: Laboratory.active().all()},
    "network_availability": {"title": "Network availability", "group": "Network",
                             "columns": ["name", "device_type", "management_ip", "status"],
                             "headers": ["Device", "Type", "IP", "Status"],
                             "query": lambda f: NetworkDevice.active().all()},
    "placement": {"title": "Placement report", "group": "Placement",
                  "columns": ["student.full_name", "drive.company.name", "status", "offer_package_lpa"],
                  "headers": ["Student", "Company", "Status", "Package"],
                  "query": lambda f: PlacementApplication.query.filter_by(is_deleted=False).all()},
    "research": {"title": "Research report", "group": "Research",
                 "columns": ["title", "journal_name", "publication_type", "publication_year", "indexing"],
                 "headers": ["Title", "Journal", "Type", "Year", "Indexing"],
                 "query": lambda f: Publication.active().all()},
}


@bp.route("/")
@login_required
@permission_required("reports.view")
def index():
    groups: dict[str, list] = {}
    for key, cfg in REPORTS.items():
        groups.setdefault(cfg["group"], []).append({"key": key, "title": cfg["title"]})
    return render_template("reports/index.html", groups=groups)


@bp.route("/run/<report_key>")
@login_required
@permission_required("reports.view")
def run(report_key):
    cfg = REPORTS.get(report_key)
    if not cfg:
        from flask import abort
        abort(404)
    filters = {k: request.args.get(k) for k in ("department_id", "course_id", "semester", "date_from", "date_to")}
    rows = cfg["query"](filters)
    flat, cols = _flat(rows, cfg["columns"])
    export = request.args.get("export")
    if export == "csv":
        return export_csv(f"{report_key}.csv", cols, flat, cfg["headers"])
    if export == "excel":
        return export_excel(f"{report_key}.xlsx", cols, flat, cfg["headers"])
    if export == "pdf":
        return export_pdf(cfg["title"], cols, flat, cfg["headers"])
    return render_template("reports/run.html", cfg=cfg, report_key=report_key,
                           rows=flat, columns=cfg["headers"], total=len(flat), filters=filters)
