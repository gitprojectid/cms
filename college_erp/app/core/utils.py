"""Generic helpers: pagination, code generation, exports."""
import csv
import io
from datetime import date, datetime

from flask import make_response

from app.extensions import db


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------
class Page:
    def __init__(self, items, page, per_page, total):
        self.items = items
        self.page = page
        self.per_page = per_page
        self.total = total
        self.pages = max(1, (total + per_page - 1) // per_page)

    @property
    def has_prev(self):
        return self.page > 1

    @property
    def has_next(self):
        return self.page < self.pages

    @property
    def prev_num(self):
        return self.page - 1

    @property
    def next_num(self):
        return self.page + 1

    def iter_pages(self, window: int = 2):
        start = max(1, self.page - window)
        end = min(self.pages, self.page + window)
        return range(start, end + 1)


def paginate(query, page: int = 1, per_page: int = 20) -> Page:
    page = max(1, int(page or 1))
    per_page = min(200, max(1, int(per_page or 20)))
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return Page(items, page, per_page, total)


# ---------------------------------------------------------------------------
# Sequential code generation
# ---------------------------------------------------------------------------
def generate_code(model, field: str, prefix: str, width: int = 5) -> str:
    year = date.today().year
    base = f"{prefix}{year}"
    last = (
        db.session.query(model)
        .filter(getattr(model, field).like(f"{base}%"))
        .order_by(getattr(model, field).desc())
        .first()
    )
    seq = 1
    if last:
        try:
            seq = int(str(getattr(last, field))[len(base):]) + 1
        except (ValueError, TypeError):
            seq = 1
    return f"{base}{seq:0{width}d}"


def generate_application_number() -> str:
    from app.models.students import StudentAdmission
    return generate_code(StudentAdmission, "application_number", "APP", 5)


def generate_admission_number() -> str:
    from app.models.students import Student
    return generate_code(Student, "admission_number", "ADM", 5)


def generate_receipt_number() -> str:
    from app.models.finance import Payment
    return generate_code(Payment, "receipt_number", "RCP", 6)


def generate_ticket_number(prefix: str = "TKT") -> str:
    from app.models.notifications import HelpdeskTicket
    return generate_code(HelpdeskTicket, "ticket_number", prefix, 6)


def generate_maintenance_number() -> str:
    from app.models.infrastructure import MaintenanceTicket
    return generate_code(MaintenanceTicket, "ticket_number", "MNT", 6)


def generate_purchase_number() -> str:
    from app.models.infrastructure import PurchaseOrder
    return generate_code(PurchaseOrder, "po_number", "PO", 5)


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------
def _rows_from(items, columns):
    for item in items:
        row = []
        for col in columns:
            value = getattr(item, col, "")
            if isinstance(value, (datetime, date)):
                value = value.strftime("%Y-%m-%d")
            row.append("" if value is None else value)
        yield row


def export_csv(filename: str, columns: list[str], items, headers: list[str] | None = None):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers or columns)
    for row in _rows_from(items, columns):
        writer.writerow(row)
    output = make_response(buf.getvalue())
    output.headers["Content-Type"] = "text/csv"
    output.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return output


def export_excel(filename: str, columns: list[str], items, headers: list[str] | None = None):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Report"
    ws.append(headers or columns)
    for row in _rows_from(items, columns):
        ws.append(row)
    for idx, _ in enumerate(headers or columns, start=1):
        ws.column_dimensions[chr(64 + idx)].width = 20
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    output = make_response(stream.getvalue())
    output.headers["Content-Type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    output.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return output


def export_pdf(title: str, columns: list[str], items, headers: list[str] | None = None):
    """Simple tabular PDF using reportlab (works without external binaries)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    stream = io.BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    elements = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
    data = [headers or columns]
    data += list(_rows_from(items, columns))
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
    ]))
    elements.append(table)
    doc.build(elements)
    stream.seek(0)
    output = make_response(stream.getvalue())
    output.headers["Content-Type"] = "application/pdf"
    output.headers["Content-Disposition"] = f"attachment; filename={title.replace(' ', '_')}.pdf"
    return output
