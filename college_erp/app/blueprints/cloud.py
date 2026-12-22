"""College Cloud - Internal Campus Storage Drive for Students and Staff."""
from __future__ import annotations

import os
import uuid
from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint, abort, current_app, flash, jsonify, redirect,
    render_template, request, send_file, url_for
)
from sqlalchemy import func
from werkzeug.utils import secure_filename

from app.core.audit import log_action
from app.core.rbac import current_user, login_required
from app.extensions import db
from app.models.campus_apps import CloudFile, CloudFolder, CloudShare
from app.models.identity import User
from app.models.institution import Department

bp = Blueprint("cloud", __name__, url_prefix="/cloud")


def _get_cloud_storage_dir(user_id: int) -> Path:
    base = Path(current_app.config.get("UPLOAD_FOLDER", "uploads")) / "cloud" / str(user_id)
    base.mkdir(parents=True, exist_ok=True)
    return base


@bp.route("/")
@bp.route("/folder/<int:folder_id>")
@login_required
def index(folder_id: int | None = None):
    user = current_user()
    current_folder = None
    breadcrumbs = []

    if folder_id:
        current_folder = db.session.get(CloudFolder, folder_id)
        if not current_folder or current_folder.user_id != user.id:
            abort(404)
        # build breadcrumbs
        p = current_folder
        while p:
            breadcrumbs.insert(0, p)
            p = p.parent

    folders = CloudFolder.query.filter_by(
        user_id=user.id, parent_id=folder_id, is_deleted=False
    ).order_by(CloudFolder.name).all()

    files = CloudFile.query.filter_by(
        user_id=user.id, folder_id=folder_id, is_deleted=False, is_trashed=False
    ).order_by(CloudFile.id.desc()).all()

    # Calculate storage quota
    used_bytes = (
        db.session.query(func.coalesce(func.sum(CloudFile.file_size), 0))
        .filter(CloudFile.user_id == user.id, CloudFile.is_deleted.is_(False))
        .scalar()
    ) or 0
    used_mb = round(used_bytes / (1024 * 1024), 2)
    # 5 GB for students, 25 GB for staff
    is_staff = any(r in {"faculty", "hod", "dean", "principal", "admin", "super_admin"} for r in user.role_codes)
    quota_mb = 25600 if is_staff else 5120
    quota_pct = min(100.0, round((used_mb / quota_mb) * 100, 1))

    # Shared with me
    from sqlalchemy import or_
    user_dept_id = user.student.department_id if user.student else (user.employee.department_id if user.employee else None)
    share_filters = [
        CloudShare.shared_with_user_id == user.id,
        CloudShare.shared_with_role.in_(user.role_codes),
    ]
    if user_dept_id:
        share_filters.append(CloudShare.shared_with_dept_id == user_dept_id)

    shared_files = (
        CloudFile.query.join(CloudShare, CloudShare.file_id == CloudFile.id)
        .filter(or_(*share_filters))
        .all()
    )

    all_users = User.query.filter_by(is_active=True, is_deleted=False).limit(100).all()
    departments = Department.active().all()

    return render_template(
        "cloud/index.html",
        folders=folders,
        files=files,
        current_folder=current_folder,
        breadcrumbs=breadcrumbs,
        used_mb=used_mb,
        quota_mb=quota_mb,
        quota_pct=quota_pct,
        shared_files=shared_files,
        all_users=all_users,
        departments=departments,
    )


@bp.route("/create-folder", methods=["POST"])
@login_required
def create_folder():
    name = request.form.get("name", "New Folder").strip()
    parent_id = request.form.get("parent_id")
    parent_id = int(parent_id) if parent_id and parent_id.isdigit() else None

    if name:
        folder = CloudFolder(
            name=name,
            user_id=current_user().id,
            parent_id=parent_id,
            color=request.form.get("color", "#3b82f6"),
        )
        db.session.add(folder)
        db.session.commit()
        flash(f"Folder '{name}' created.", "success")

    if parent_id:
        return redirect(url_for("cloud.index", folder_id=parent_id))
    return redirect(url_for("cloud.index"))


@bp.route("/upload", methods=["POST"])
@login_required
def upload():
    uploaded_file = request.files.get("file")
    folder_id = request.form.get("folder_id")
    folder_id = int(folder_id) if folder_id and folder_id.isdigit() else None

    if not uploaded_file or not uploaded_file.filename:
        flash("No file selected.", "danger")
        return redirect(request.referrer or url_for("cloud.index"))

    user = current_user()
    orig_name = secure_filename(uploaded_file.filename) or "file"
    storage_dir = _get_cloud_storage_dir(user.id)
    unique_name = f"{uuid.uuid4().hex[:12]}_{orig_name}"
    dest_path = storage_dir / unique_name

    uploaded_file.save(str(dest_path))
    file_size = os.path.getsize(str(dest_path))
    mime_type = uploaded_file.mimetype or "application/octet-stream"

    record = CloudFile(
        user_id=user.id,
        folder_id=folder_id,
        filename=unique_name,
        original_name=orig_name,
        file_path=str(dest_path),
        file_size=file_size,
        mime_type=mime_type,
    )
    db.session.add(record)
    log_action("upload", "CloudFile", None, f"Uploaded {orig_name} ({file_size} bytes)", commit=False)
    db.session.commit()

    flash(f"'{orig_name}' uploaded to Campus Cloud.", "success")
    if folder_id:
        return redirect(url_for("cloud.index", folder_id=folder_id))
    return redirect(url_for("cloud.index"))


@bp.route("/download/<int:file_id>")
@login_required
def download(file_id: int):
    cfile = db.session.get(CloudFile, file_id)
    if not cfile or cfile.is_deleted:
        abort(404)

    # Permission check: owner or shared
    user = current_user()
    is_owner = cfile.user_id == user.id
    is_shared = CloudShare.query.filter_by(file_id=cfile.id).filter(
        (CloudShare.shared_with_user_id == user.id)
        | (CloudShare.shared_with_role.in_(user.role_codes))
        | (CloudShare.shared_with_dept_id == user.department_id)
        | (CloudShare.is_public_campus_link.is_(True))
    ).first() is not None

    if not is_owner and not is_shared and not user.is_superuser:
        abort(403)

    cfile.download_count = (cfile.download_count or 0) + 1
    db.session.commit()

    if not os.path.exists(cfile.file_path):
        flash("File content not found on server storage.", "danger")
        return redirect(url_for("cloud.index"))

    return send_file(
        cfile.file_path,
        as_attachment=True,
        download_name=cfile.original_name,
        mimetype=cfile.mime_type,
    )


@bp.route("/preview/<int:file_id>")
@login_required
def preview(file_id: int):
    cfile = db.session.get(CloudFile, file_id)
    if not cfile or cfile.is_deleted or not os.path.exists(cfile.file_path):
        abort(404)

    return send_file(
        cfile.file_path,
        as_attachment=False,
        download_name=cfile.original_name,
        mimetype=cfile.mime_type,
    )


@bp.route("/delete/<int:file_id>", methods=["POST"])
@login_required
def delete_file(file_id: int):
    cfile = db.session.get(CloudFile, file_id)
    if not cfile or cfile.user_id != current_user().id:
        abort(403)
    folder_id = cfile.folder_id
    cfile.is_trashed = True
    cfile.soft_delete(commit=True)
    flash(f"'{cfile.original_name}' moved to trash.", "info")
    if folder_id:
        return redirect(url_for("cloud.index", folder_id=folder_id))
    return redirect(url_for("cloud.index"))


@bp.route("/share/<int:file_id>", methods=["POST"])
@login_required
def share_file(file_id: int):
    cfile = db.session.get(CloudFile, file_id)
    if not cfile or cfile.user_id != current_user().id:
        abort(403)

    user_id = request.form.get("target_user_id")
    role = request.form.get("target_role")
    dept_id = request.form.get("target_dept_id")
    access = request.form.get("access_level", "download")

    share = CloudShare(
        file_id=cfile.id,
        shared_by_user_id=current_user().id,
        shared_with_user_id=int(user_id) if user_id and user_id.isdigit() else None,
        shared_with_role=role if role else None,
        shared_with_dept_id=int(dept_id) if dept_id and dept_id.isdigit() else None,
        access_level=access,
        is_public_campus_link=request.form.get("is_public") == "on",
        share_token=uuid.uuid4().hex,
    )
    db.session.add(share)
    db.session.commit()
    flash(f"'{cfile.original_name}' shared successfully. Share token: {share.share_token}", "success")
    return redirect(request.referrer or url_for("cloud.index"))


@bp.route("/public/<token>")
def public_share(token: str):
    """Direct campus access to a shared file using its cryptographic token."""
    share = CloudShare.query.filter_by(share_token=token).first()
    if not share or not share.file or share.file.is_deleted or not os.path.exists(share.file.file_path):
        abort(404)

    share.file.download_count = (share.file.download_count or 0) + 1
    db.session.commit()

    return send_file(
        share.file.file_path,
        as_attachment=True,
        download_name=share.file.original_name,
        mimetype=share.file.mime_type,
    )


@bp.route("/text-preview/<int:file_id>")
@login_required
def text_preview(file_id: int):
    """Return snippet of text/code/markdown file for instant in-browser modal rendering."""
    cfile = db.session.get(CloudFile, file_id)
    if not cfile or cfile.is_deleted or not os.path.exists(cfile.file_path):
        return jsonify({"error": "File not found"}), 404

    # Read up to 64KB for preview
    try:
        with open(cfile.file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read(65536)
        return jsonify({
            "status": "ok",
            "filename": cfile.original_name,
            "mime_type": cfile.mime_type,
            "content": content,
            "file_size": cfile.file_size,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
