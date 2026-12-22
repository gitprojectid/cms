"""Research and development dashboard."""
from flask import Blueprint, render_template
from sqlalchemy import func

from app.core.rbac import login_required, permission_required
from app.extensions import db
from app.models.research import Patent, Publication, ResearchProject

bp = Blueprint("research_ops", __name__, url_prefix="/research")


@bp.route("/dashboard")
@login_required
@permission_required("research.view")
def dashboard():
    projects = ResearchProject.active().count()
    ongoing = ResearchProject.active().filter_by(status="ongoing").count()
    grants = db.session.query(func.coalesce(func.sum(ResearchProject.grant_amount), 0)).filter(
        ResearchProject.is_deleted.is_(False)).scalar() or 0
    publications = Publication.active().count()
    patents = Patent.active().count()
    by_indexing = db.session.query(Publication.indexing, func.count(Publication.id)).filter(
        Publication.is_deleted.is_(False)).group_by(Publication.indexing).all()
    recent = Publication.active().order_by(Publication.id.desc()).limit(10).all()
    return render_template("research/dashboard.html", projects=projects, ongoing=ongoing,
                           grants=float(grants), publications=publications, patents=patents,
                           by_indexing=by_indexing, recent=recent)
