"""Campus infrastructure, laboratories, assets, maintenance, inventory, procurement."""
from app.extensions import db
from app.models.base import BaseModel


class Laboratory(BaseModel):
    __tablename__ = "laboratories"

    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(20))
    lab_type = db.Column(db.String(60))  # computer/networking/electronics/chemistry...
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"))
    floor = db.Column(db.Integer)
    capacity = db.Column(db.Integer, default=0)
    in_charge_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    assistant_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    operating_hours = db.Column(db.String(60))
    network_config = db.Column(db.Text)
    safety_info = db.Column(db.Text)

    department = db.relationship("Department")
    room = db.relationship("Room")
    in_charge = db.relationship("Employee", foreign_keys=[in_charge_id])
    equipment = db.relationship("LaboratoryEquipment", back_populates="laboratory", cascade="all, delete-orphan")


class LaboratoryEquipment(BaseModel):
    __tablename__ = "laboratory_equipment"

    laboratory_id = db.Column(db.Integer, db.ForeignKey("laboratories.id"))
    asset_number = db.Column(db.String(40), unique=True)
    serial_number = db.Column(db.String(60))
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(60))  # computer/oscilloscope/router/printer...
    manufacturer = db.Column(db.String(120))
    model = db.Column(db.String(120))
    purchase_date = db.Column(db.Date)
    warranty_until = db.Column(db.Date)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"))
    cost = db.Column(db.Numeric(12, 2), default=0)
    condition = db.Column(db.String(30), default="working")  # working/faulty/under_repair/scrapped
    amc_details = db.Column(db.String(255))
    last_calibration = db.Column(db.Date)

    laboratory = db.relationship("Laboratory", back_populates="equipment")


class Asset(BaseModel):
    __tablename__ = "assets"

    asset_tag = db.Column(db.String(40), unique=True, index=True)
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(60))
    location = db.Column(db.String(150))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"))
    purchase_date = db.Column(db.Date)
    purchase_cost = db.Column(db.Numeric(12, 2), default=0)
    current_value = db.Column(db.Numeric(12, 2), default=0)
    depreciation_rate = db.Column(db.Numeric(5, 2), default=0)
    warranty_until = db.Column(db.Date)
    amc_until = db.Column(db.Date)
    condition = db.Column(db.String(30), default="good")
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    status = db.Column(db.String(20), default="in_use")

    assignments = db.relationship("AssetAssignment", back_populates="asset", cascade="all, delete-orphan")


class AssetAssignment(BaseModel):
    __tablename__ = "asset_assignments"

    asset_id = db.Column(db.Integer, db.ForeignKey("assets.id"), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    assigned_on = db.Column(db.Date)
    returned_on = db.Column(db.Date)
    remarks = db.Column(db.String(255))

    asset = db.relationship("Asset", back_populates="assignments")


class MaintenanceTicket(BaseModel):
    __tablename__ = "maintenance_tickets"

    ticket_number = db.Column(db.String(30), unique=True, index=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(60))  # electrical/plumbing/network/cleaning/civil
    description = db.Column(db.Text)
    location = db.Column(db.String(150))
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"))
    raised_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    priority = db.Column(db.String(20), default="medium")  # low/medium/high/critical
    status = db.Column(db.String(20), default="new")  # new/assigned/in_progress/pending/resolved/closed
    sla_hours = db.Column(db.Integer, default=48)
    cost_estimate = db.Column(db.Numeric(12, 2), default=0)
    photo_path = db.Column(db.String(255))
    resolved_at = db.Column(db.DateTime)
    closed_at = db.Column(db.DateTime)

    logs = db.relationship("MaintenanceLog", back_populates="ticket", cascade="all, delete-orphan")


class MaintenanceLog(BaseModel):
    __tablename__ = "maintenance_logs"

    ticket_id = db.Column(db.Integer, db.ForeignKey("maintenance_tickets.id"), nullable=False)
    note = db.Column(db.Text)
    status = db.Column(db.String(20))
    logged_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    cost = db.Column(db.Numeric(12, 2), default=0)

    ticket = db.relationship("MaintenanceTicket", back_populates="logs")


class UtilityRecord(BaseModel):
    __tablename__ = "utility_records"

    utility_type = db.Column(db.String(40))  # electricity/water/generator/solar/internet
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    reading_date = db.Column(db.Date)
    consumption = db.Column(db.Numeric(12, 2), default=0)
    unit = db.Column(db.String(20))
    cost = db.Column(db.Numeric(12, 2), default=0)


class Vendor(BaseModel):
    __tablename__ = "vendors"

    name = db.Column(db.String(180), nullable=False)
    code = db.Column(db.String(20), unique=True)
    contact_person = db.Column(db.String(150))
    phone = db.Column(db.String(30))
    email = db.Column(db.String(150))
    address = db.Column(db.String(255))
    gst_number = db.Column(db.String(30))
    category = db.Column(db.String(60))
    rating = db.Column(db.Numeric(3, 1), default=0)
    is_active = db.Column(db.Boolean, default=True)


class InventoryItem(BaseModel):
    __tablename__ = "inventory_items"

    item_code = db.Column(db.String(30), unique=True)
    name = db.Column(db.String(180), nullable=False)
    category = db.Column(db.String(60))
    unit = db.Column(db.String(20), default="nos")
    quantity = db.Column(db.Numeric(12, 2), default=0)
    reorder_level = db.Column(db.Numeric(12, 2), default=0)
    unit_price = db.Column(db.Numeric(12, 2), default=0)
    location = db.Column(db.String(120))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))


class PurchaseOrder(BaseModel):
    __tablename__ = "purchase_orders"

    po_number = db.Column(db.String(30), unique=True, index=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    requisition_note = db.Column(db.Text)
    total_amount = db.Column(db.Numeric(12, 2), default=0)
    order_date = db.Column(db.Date)
    expected_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="draft")
    # draft/pending_approval/approved/ordered/received/inspected/completed/cancelled
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    received_date = db.Column(db.Date)
    inspection_status = db.Column(db.String(20))

    vendor = db.relationship("Vendor")
    items = db.relationship("PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan")


class PurchaseOrderItem(BaseModel):
    __tablename__ = "purchase_order_items"

    purchase_order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("inventory_items.id"))
    description = db.Column(db.String(200))
    quantity = db.Column(db.Numeric(12, 2), default=0)
    unit_price = db.Column(db.Numeric(12, 2), default=0)
    total = db.Column(db.Numeric(12, 2), default=0)

    purchase_order = db.relationship("PurchaseOrder", back_populates="items")


class StockTransaction(BaseModel):
    __tablename__ = "stock_transactions"

    item_id = db.Column(db.Integer, db.ForeignKey("inventory_items.id"))
    transaction_type = db.Column(db.String(20))  # in/out/transfer
    quantity = db.Column(db.Numeric(12, 2), default=0)
    reference = db.Column(db.String(80))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    note = db.Column(db.String(255))
    transaction_date = db.Column(db.Date)
