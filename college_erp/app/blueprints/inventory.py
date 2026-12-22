"""Inventory and procurement dashboard with stock operations."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import func

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.core.utils import generate_purchase_number
from app.extensions import db
from app.models.infrastructure import (InventoryItem, PurchaseOrder,
                                       StockTransaction, Vendor)

bp = Blueprint("inventory_ops", __name__, url_prefix="/inventory")


@bp.route("/dashboard")
@login_required
@permission_required("inventory.view")
def dashboard():
    items = InventoryItem.active().count()
    low_stock = [i for i in InventoryItem.active().all() if (i.quantity or 0) <= (i.reorder_level or 0)]
    open_po = PurchaseOrder.query.filter(
        PurchaseOrder.is_deleted.is_(False),
        PurchaseOrder.status.in_(["draft", "pending_approval", "approved", "ordered"])).count()
    value = db.session.query(func.coalesce(func.sum(InventoryItem.quantity * InventoryItem.unit_price), 0)).scalar() or 0
    return render_template("inventory/dashboard.html", items=items, low_stock=low_stock,
                           open_po=open_po, value=float(value))


@bp.route("/stock", methods=["POST"])
@login_required
@permission_required("inventory.edit")
def stock():
    item = db.session.get(InventoryItem, int(request.form["item_id"]))
    if not item:
        flash("Item not found.", "danger")
        return redirect(url_for("inventory_ops.dashboard"))
    qty = float(request.form.get("quantity") or 0)
    txn_type = request.form.get("transaction_type", "in")
    if txn_type == "in":
        item.quantity = (item.quantity or 0) + qty
    elif txn_type == "out":
        item.quantity = max(0, (item.quantity or 0) - qty)
    db.session.add(StockTransaction(item_id=item.id, transaction_type=txn_type, quantity=qty,
                                    reference=request.form.get("reference"), transaction_date=date.today(),
                                    note=request.form.get("note")))
    log_action("stock", "InventoryItem", item.id, f"Stock {txn_type} {qty}", commit=False)
    db.session.commit()
    flash("Stock updated.", "success")
    return redirect(url_for("inventory_ops.dashboard"))


@bp.route("/purchase-order", methods=["POST"])
@login_required
@permission_required("inventory.create")
def purchase_order():
    po = PurchaseOrder(po_number=generate_purchase_number(),
                       vendor_id=request.form.get("vendor_id") or None,
                       requisition_note=request.form.get("requisition_note"),
                       total_amount=request.form.get("total_amount") or 0,
                       order_date=date.today(), status="pending_approval",
                       created_by_id=current_user().id)
    db.session.add(po)
    log_action("create", "PurchaseOrder", None, f"PO {po.po_number} raised", commit=False)
    db.session.commit()
    flash(f"Purchase order {po.po_number} raised for approval.", "success")
    return redirect(url_for("inventory_ops.dashboard"))
