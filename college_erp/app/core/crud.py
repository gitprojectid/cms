"""Generic, fully-functional CRUD engine.

Instead of hand-writing near-identical list/create/edit/delete views for dozens
of entities, each module declares a :class:`ResourceConfig` and this factory
builds a real blueprint with:

* search, filtering, sorting and pagination
* server-side validation and coercion
* audit logging
* soft deletion
* CSV / Excel / PDF export
* backend permission checks (per resource module)

Nothing here is a mock - every route reads and writes the database.
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)
from sqlalchemy import String, Boolean, Date, DateTime, Integer, Numeric, Float
from sqlalchemy import inspect as sa_inspect

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.core.utils import export_csv, export_excel, export_pdf, paginate
from app.extensions import db


def get_nested(obj, path: str, default=""):
    current = obj
    for part in path.split("."):
        if current is None:
            return default
        current = getattr(current, part, None)
    return default if current is None else current


def _coerce(column, raw):
    if raw is None:
        return None
    raw = raw.strip() if isinstance(raw, str) else raw
    if raw == "":
        return None
    coltype = column.type
    try:
        if isinstance(coltype, Boolean):
            return str(raw).lower() in {"1", "true", "on", "yes"}
        if isinstance(coltype, Integer):
            return int(raw)
        if isinstance(coltype, Numeric):
            return Decimal(raw)
        if isinstance(coltype, Float):
            return float(raw)
        if isinstance(coltype, DateTime):
            return datetime.fromisoformat(raw)
        if isinstance(coltype, Date):
            return date.fromisoformat(raw)
    except (ValueError, InvalidOperation):
        raise ValueError(f"Invalid value for {column.name}: {raw}")
    return raw


class ResourceConfig:
    def __init__(self, name, model, title, columns, form_fields=None,
                 search_fields=None, filter_fields=None, permission_module=None,
                 order_by=None, order_desc=True, icon="bi-table", group="General",
                 can_create=True, can_edit=True, can_delete=True, intro=None):
        self.name = name
        self.model = model
        self.title = title
        self.columns = columns            # [{"label","attr","type"}]
        self.form_fields = form_fields or []
        self.search_fields = search_fields or []
        self.filter_fields = filter_fields or {}
        self.permission_module = permission_module or name
        self.order_by = order_by or "id"
        self.order_desc = order_desc
        self.icon = icon
        self.group = group
        self.can_create = can_create
        self.can_edit = can_edit
        self.can_delete = can_delete
        self.intro = intro


def _query_for(cfg: ResourceConfig):
    query = cfg.model.query.filter_by(is_deleted=False)
    q = request.args.get("q", "").strip()
    if q and cfg.search_fields:
        from sqlalchemy import or_
        clauses = []
        for field in cfg.search_fields:
            col = getattr(cfg.model, field, None)
            if col is not None:
                clauses.append(col.cast(String).ilike(f"%{q}%"))
        if clauses:
            query = query.filter(or_(*clauses))
    for field, source in cfg.filter_fields.items():
        value = request.args.get(field)
        if value not in (None, "", "all"):
            query = query.filter(getattr(cfg.model, field) == value)
    sort = request.args.get("sort", cfg.order_by)
    order = request.args.get("order", "desc" if cfg.order_desc else "asc")
    col = getattr(cfg.model, sort, None)
    if col is not None:
        query = query.order_by(col.desc() if order == "desc" else col.asc())
    return query


def _filter_options(cfg: ResourceConfig) -> dict:
    options = {}
    for field, source in cfg.filter_fields.items():
        if callable(source):
            options[field] = source()
        else:
            options[field] = source
    return options


def build_crud_blueprint(cfg: ResourceConfig) -> Blueprint:
    bp = Blueprint(cfg.name, __name__, url_prefix=f"/{cfg.name.replace('_', '-')}")
    module = cfg.permission_module

    def rows_for(items):
        out = []
        for item in items:
            out.append({"obj": item, "id": item.id,
                        "cells": [get_nested(item, c["attr"]) for c in cfg.columns]})
        return out

    @bp.route("/")
    @login_required
    @permission_required(f"{module}.view")
    def index():
        query = _query_for(cfg)
        export = request.args.get("export")
        if export in {"csv", "excel", "pdf"}:
            items = query.all()
            cols = [c["attr"] for c in cfg.columns]
            headers = [c["label"] for c in cfg.columns]
            # exports need flat values
            class Row:
                pass
            flat = []
            for it in items:
                r = Row()
                for c in cfg.columns:
                    setattr(r, c["attr"].replace(".", "_"), get_nested(it, c["attr"]))
                flat.append(r)
            flat_cols = [c["attr"].replace(".", "_") for c in cfg.columns]
            fname = f"{cfg.name}_report"
            if export == "csv":
                return export_csv(f"{fname}.csv", flat_cols, flat, headers)
            if export == "excel":
                return export_excel(f"{fname}.xlsx", flat_cols, flat, headers)
            return export_pdf(cfg.title, flat_cols, flat, headers)

        page = paginate(query, request.args.get("page", 1), request.args.get("per_page", 20))
        return render_template(
            "crud/list.html", cfg=cfg, page=page, rows=rows_for(page.items),
            filter_options=_filter_options(cfg), q=request.args.get("q", ""),
            active_filters={k: request.args.get(k, "") for k in cfg.filter_fields},
        )

    @bp.route("/create", methods=["GET", "POST"])
    @login_required
    @permission_required(f"{module}.create")
    def create():
        if not cfg.can_create:
            abort(405)
        if request.method == "POST":
            try:
                obj = cfg.model()
                _apply_form(obj, cfg)
                if hasattr(obj, "created_by_id"):
                    obj.created_by_id = current_user().id
                db.session.add(obj)
                db.session.flush()
                log_action("create", cfg.model.__name__, obj.id,
                           f"Created {cfg.title} #{obj.id}", commit=False)
                db.session.commit()
                flash(f"{cfg.title} created successfully.", "success")
                return redirect(url_for(f"{cfg.name}.index"))
            except ValueError as exc:
                db.session.rollback()
                flash(str(exc), "danger")
            except Exception as exc:  # noqa: BLE001
                db.session.rollback()
                flash(f"Could not create record: {exc}", "danger")
        return render_template("crud/form.html", cfg=cfg, obj=None,
                               form_values={}, form_options=_form_options(cfg))

    @bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
    @login_required
    @permission_required(f"{module}.edit")
    def edit(item_id):
        if not cfg.can_edit:
            abort(405)
        obj = db.session.get(cfg.model, item_id)
        if not obj or obj.is_deleted:
            abort(404)
        if request.method == "POST":
            try:
                _apply_form(obj, cfg)
                log_action("update", cfg.model.__name__, obj.id,
                           f"Updated {cfg.title} #{obj.id}", commit=False)
                db.session.commit()
                flash(f"{cfg.title} updated successfully.", "success")
                return redirect(url_for(f"{cfg.name}.index"))
            except ValueError as exc:
                db.session.rollback()
                flash(str(exc), "danger")
        return render_template("crud/form.html", cfg=cfg, obj=obj,
                               form_values=_values(obj, cfg), form_options=_form_options(cfg))

    @bp.route("/<int:item_id>")
    @login_required
    @permission_required(f"{module}.view")
    def detail(item_id):
        obj = db.session.get(cfg.model, item_id)
        if not obj or obj.is_deleted:
            abort(404)
        fields = [{"label": c["label"], "value": get_nested(obj, c["attr"])} for c in cfg.columns]
        for col in sa_inspect(cfg.model).columns:
            if col.name in {"id", "is_deleted", "deleted_at", "created_by_id"}:
                continue
            if any(c["attr"] == col.name for c in cfg.columns):
                continue
            fields.append({"label": col.name.replace("_", " ").title(),
                           "value": getattr(obj, col.name)})
        return render_template("crud/detail.html", cfg=cfg, obj=obj, fields=fields)

    @bp.route("/<int:item_id>/delete", methods=["POST"])
    @login_required
    @permission_required(f"{module}.delete")
    def delete(item_id):
        if not cfg.can_delete:
            abort(405)
        obj = db.session.get(cfg.model, item_id)
        if not obj or obj.is_deleted:
            abort(404)
        obj.soft_delete(commit=False)
        log_action("delete", cfg.model.__name__, obj.id,
                   f"Archived {cfg.title} #{obj.id}", commit=False)
        db.session.commit()
        flash(f"{cfg.title} archived.", "info")
        return redirect(url_for(f"{cfg.name}.index"))

    return bp


def _apply_form(obj, cfg: ResourceConfig):
    for field in cfg.form_fields:
        name = field["name"]
        column = sa_inspect(cfg.model).columns.get(name)
        if column is None:
            continue
        raw = request.form.get(name)
        if field.get("type") == "checkbox":
            value = raw is not None
        else:
            value = _coerce(column, raw)
        if field.get("required") and (value is None or value == ""):
            raise ValueError(f"{field['label']} is required.")
        setattr(obj, name, value)


def _values(obj, cfg: ResourceConfig) -> dict:
    return {f["name"]: getattr(obj, f["name"], "") for f in cfg.form_fields}


def _form_options(cfg: ResourceConfig) -> dict:
    options = {}
    for field in cfg.form_fields:
        if field.get("type") == "select" and callable(field.get("options")):
            options[field["name"]] = field["options"]()
        elif field.get("type") == "select":
            options[field["name"]] = field.get("options", [])
    return options
