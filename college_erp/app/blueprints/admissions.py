"""Admission management ERP with the full application -> student workflow."""
from datetime import date

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.core.services import fee_account, provision_email, send_notification
from app.core.utils import (export_csv, export_excel, generate_admission_number,
                            generate_application_number, paginate)
from app.extensions import db
from app.models.finance import Invoice
from app.models.identity import Role, User
from app.models.students import Student, StudentAdmission, StudentGuardian

bp = Blueprint("admissions", __name__, url_prefix="/admissions")

STATUS_FLOW = ["submitted", "under_review", "merit_listed", "counselled", "allotted",
               "confirmed", "rejected", "waitlisted", "cancelled"]


@bp.route("/")
@login_required
@permission_required("admissions.view")
def index():
    query = StudentAdmission.query.filter_by(is_deleted=False)
    status = request.args.get("status")
    if status and status != "all":
        query = query.filter_by(status=status)
    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(db.or_(StudentAdmission.applicant_name.ilike(f"%{q}%"),
                                    StudentAdmission.application_number.ilike(f"%{q}%")))
    export = request.args.get("export")
    cols = ["application_number", "applicant_name", "category", "merit_rank", "status"]
    headers = ["Application No", "Applicant", "Category", "Merit rank", "Status"]
    if export in {"csv", "excel"}:
        items = query.all()
        if export == "csv":
            return export_csv("admissions.csv", cols, items, headers)
        return export_excel("admissions.xlsx", cols, items, headers)
    page = paginate(query.order_by(StudentAdmission.id.desc()), request.args.get("page", 1))
    counts = {s: StudentAdmission.query.filter_by(status=s, is_deleted=False).count() for s in STATUS_FLOW}
    return render_template("admissions/index.html", page=page, statuses=STATUS_FLOW,
                           active_status=status or "all", counts=counts, q=q)


@bp.route("/create", methods=["GET", "POST"])
@login_required
@permission_required("admissions.create")
def create():
    from app.models.institution import Course, Department
    if request.method == "POST":
        admission = StudentAdmission(
            application_number=generate_application_number(),
            applicant_name=request.form.get("applicant_name", "").strip(),
            date_of_birth=request.form.get("date_of_birth") or None,
            gender=request.form.get("gender"),
            email=request.form.get("email"),
            phone=request.form.get("phone"),
            parent_name=request.form.get("parent_name"),
            parent_phone=request.form.get("parent_phone"),
            address=request.form.get("address"),
            sslc_marks=request.form.get("sslc_marks") or None,
            hsc_marks=request.form.get("hsc_marks") or None,
            entrance_score=request.form.get("entrance_score") or None,
            applied_course_id=request.form.get("applied_course_id") or None,
            preferred_department_id=request.form.get("preferred_department_id") or None,
            category=request.form.get("category"),
            quota=request.form.get("quota"),
            status="submitted",
            created_by_id=current_user().id,
        )
        if not admission.applicant_name:
            flash("Applicant name is required.", "danger")
        else:
            db.session.add(admission)
            db.session.flush()
            log_action("create", "StudentAdmission", admission.id,
                       f"Application {admission.application_number} submitted", commit=False)
            db.session.commit()
            flash(f"Application {admission.application_number} created.", "success")
            return redirect(url_for("admissions.detail", admission_id=admission.id))
    return render_template("admissions/form.html", courses=Course.active().all(),
                           departments=Department.active().all())


@bp.route("/<int:admission_id>")
@login_required
@permission_required("admissions.view")
def detail(admission_id):
    admission = db.session.get(StudentAdmission, admission_id)
    if not admission or admission.is_deleted:
        abort(404)
    return render_template("admissions/detail.html", admission=admission, statuses=STATUS_FLOW)


@bp.route("/<int:admission_id>/status", methods=["POST"])
@login_required
@permission_required("admissions.edit")
def update_status(admission_id):
    admission = db.session.get(StudentAdmission, admission_id)
    if not admission:
        abort(404)
    new_status = request.form.get("status")
    if new_status not in STATUS_FLOW:
        flash("Invalid status.", "danger")
        return redirect(url_for("admissions.detail", admission_id=admission_id))
    old = admission.status
    admission.status = new_status
    admission.remarks = request.form.get("remarks", admission.remarks)
    if request.form.get("merit_rank"):
        admission.merit_rank = int(request.form.get("merit_rank"))
    log_action("update", "StudentAdmission", admission.id, f"Status {old} -> {new_status}", commit=False)
    db.session.commit()
    flash(f"Application status changed to {new_status}.", "success")
    return redirect(url_for("admissions.detail", admission_id=admission_id))


@bp.route("/<int:admission_id>/confirm", methods=["POST"])
@login_required
@permission_required("admissions.edit")
def confirm(admission_id):
    """Confirm an admission: create the student profile, ERP login, fee account,
    institutional email and initial fee statement as one transaction."""
    admission = db.session.get(StudentAdmission, admission_id)
    if not admission:
        abort(404)
    if admission.student_id:
        flash("Admission already confirmed.", "warning")
        return redirect(url_for("admissions.detail", admission_id=admission_id))

    try:
        admission_number = generate_admission_number()
        student = Student(
            admission_number=admission_number,
            registration_number=admission_number,
            full_name=admission.applicant_name,
            date_of_birth=admission.date_of_birth,
            gender=admission.gender,
            email=admission.email,
            phone=admission.phone,
            department_id=admission.preferred_department_id,
            course_id=admission.applied_course_id,
            admission_date=date.today(),
            category=admission.category,
            quota=admission.quota,
            current_year=1,
            current_semester=1,
            lifecycle_status="active",
            created_by_id=current_user().id,
        )
        db.session.add(student)
        db.session.flush()

        # ERP login account
        username = admission_number.lower()
        user = User(username=username, email=admission.email or f"{username}@college.local",
                    full_name=admission.applicant_name, is_active=True,
                    must_change_password=True, created_by_id=current_user().id)
        user.set_password("Student@123")
        role = Role.query.filter_by(code="student").first()
        if role:
            user.roles.append(role)
        db.session.add(user)
        db.session.flush()
        student.user_id = user.id

        # primary guardian
        if admission.parent_name:
            db.session.add(StudentGuardian(student_id=student.id, name=admission.parent_name,
                                           relation="guardian", phone=admission.parent_phone))

        # initial fee statement (tuition fee placeholder from fee structure if present)
        from app.models.finance import FeeStructure
        structure = FeeStructure.query.filter_by(
            course_id=admission.applied_course_id, is_deleted=False).first()
        amount = structure.total_amount if structure else 0
        invoice = Invoice(invoice_number=f"INV{admission_number}", student_id=student.id,
                          description="Initial admission fee statement", amount=amount,
                          due_date=date.today(), status="unpaid" if amount else "paid")
        db.session.add(invoice)
        db.session.flush()
        fee_account(student.id)

        admission.student_id = student.id
        admission.status = "confirmed"
        admission.admission_number = admission_number
        from app.models.base import utcnow
        admission.confirmed_at = utcnow()

        provision_email(user, "student")
        send_notification(user.id, "Admission confirmed",
                          f"Welcome {student.full_name}. Your admission number is {admission_number}.",
                          category="academic")
        log_action("confirm", "StudentAdmission", admission.id,
                   f"Admission confirmed, student #{student.id} created", commit=False)
        db.session.commit()
        flash(f"Admission confirmed. Student {admission_number} created.", "success")
    except Exception as exc:  # noqa: BLE001
        db.session.rollback()
        flash(f"Could not confirm admission: {exc}", "danger")
    return redirect(url_for("admissions.detail", admission_id=admission_id))


@bp.route("/merit-list")
@login_required
@permission_required("admissions.view")
def merit_list():
    apps = StudentAdmission.query.filter(
        StudentAdmission.is_deleted.is_(False),
        StudentAdmission.status.in_(["submitted", "under_review", "merit_listed"]),
    ).all()

    def score(a):
        return float(a.hsc_marks or 0) + float(a.entrance_score or 0)

    apps.sort(key=score, reverse=True)
    for idx, a in enumerate(apps, start=1):
        a.merit_rank = idx
    db.session.commit()
    return render_template("admissions/merit_list.html", applications=apps)
