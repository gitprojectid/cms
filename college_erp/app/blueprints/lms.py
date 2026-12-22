"""Learning Management System dashboard."""
from flask import Blueprint, render_template

from app.core.rbac import login_required, permission_required
from app.extensions import db
from app.models.lms import (CourseMaterial, ForumThread, OnlineClass, Quiz,
                            QuizAttempt)

bp = Blueprint("lms_ops", __name__, url_prefix="/lms")


@bp.route("/dashboard")
@login_required
@permission_required("lms.view")
def dashboard():
    materials = CourseMaterial.active().count()
    classes = OnlineClass.active().count()
    quizzes = Quiz.active().count()
    threads = ForumThread.active().count()
    attempts = QuizAttempt.query.filter_by(is_deleted=False).count()
    recent = CourseMaterial.active().order_by(CourseMaterial.id.desc()).limit(10).all()
    upcoming = OnlineClass.active().order_by(OnlineClass.scheduled_at).limit(10).all()
    return render_template("lms/dashboard.html", materials=materials, classes=classes,
                           quizzes=quizzes, threads=threads, attempts=attempts,
                           recent=recent, upcoming=upcoming)
