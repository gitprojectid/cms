"""Fees counter, receipts, collection and outstanding reports."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.core.services import fee_account, record_payment, send_notification
from app.core.utils import export_excel, paginate
from app.extensions import db
from app.models.finance import Invoice, Payment, Receipt
from app.models.students import Student

bp = Blueprint("fees_ops", __name__, url_prefix="/fees")


@bp.route("/counter", methods=["GET", "POST"])
@login_required
@permission_required("fees.create")
def counter():
    students = Student.active().order_by(Student.full_name).all()
    selected = request.values.get("student_id")
    student = db.session.get(Student, int(selected)) if selected else None
    invoices = []
    account = None
    if student:
        invoices = Invoice.query.filter_by(student_id=student.id, is_deleted=False).all()
        account = fee_account(student.id)

    if request.method == "POST" and request.form.get("save") == "1":
        student_id = int(request.form["student_id"])
        amount = request.form["amount"]
        method = request.form.get("method", "cash")
        invoice_id = request.form.get("invoice_id") or None
        try:
            payment = record_payment(student_id, amount, method=method,
                                     invoice_id=int(invoice_id) if invoice_id else None,
                                     collected_by_id=current_user().id,
                                     transaction_ref=request.form.get("transaction_ref"),
                                     remarks=request.form.get("remarks", ""))
            if student and student.user_id:
                send_notification(student.user_id, "Fee payment received",
                                  f"Payment of {amount} received. Receipt {payment.receipt_number}.",
                                  category="fee")
                db.session.commit()
            flash(f"Payment recorded. Receipt {payment.receipt_number}.", "success")
            return redirect(url_for("fees_ops.receipt", payment_id=payment.id))
        except Exception as exc:  # noqa: BLE001
            flash(f"Payment failed: {exc}", "danger")

    return render_template("fees/counter.html", students=students, student=student,
                           invoices=invoices, account=account)


@bp.route("/receipt/<int:payment_id>")
@login_required
@permission_required("fees.view")
def receipt(payment_id):
    payment = db.session.get(Payment, payment_id)
    if not payment:
        abort(404)
    receipt = Receipt.query.filter_by(payment_id=payment.id).first()
    return render_template("fees/receipt.html", payment=payment, receipt=receipt)


@bp.route("/collection-report")
@login_required
@permission_required("fees.view")
def collection_report():
    query = Payment.query.filter_by(is_deleted=False, status="success")
    method = request.args.get("method")
    if method and method != "all":
        query = query.filter_by(method=method)
    if request.args.get("export") == "excel":
        items = query.all()
        return export_excel("fee_collection.xlsx",
                            ["receipt_number", "student_id", "amount", "method", "paid_on"],
                            items, ["Receipt", "Student", "Amount", "Method", "Paid on"])
    page = paginate(query.order_by(Payment.id.desc()), request.args.get("page", 1))
    total = sum(float(p.amount or 0) for p in query.all())
    return render_template("fees/collection_report.html", page=page, total=total, method=method or "all")


@bp.route("/outstanding")
@login_required
@permission_required("fees.view")
def outstanding():
    rows = []
    for student in Student.active().all():
        account = fee_account(student.id)
        if account.balance and account.balance > 0:
            rows.append({"student": student, "account": account})
    db.session.commit()
    rows.sort(key=lambda r: float(r["account"].balance), reverse=True)
    return render_template("fees/outstanding.html", rows=rows)
