"""Examination control: eligibility, hall tickets, marks entry and results."""
from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)

from app.core.audit import log_action
from app.core.events import emit
from app.core.rbac import current_user, login_required, permission_required
from app.core.services import (compute_result, generate_hall_ticket,
                               hall_ticket_eligibility)
from app.extensions import db
from app.models.examinations import (ExamRegistration, ExamSubject, Examination,
                                     HallTicket, Mark, Result)
from app.models.students import Student

bp = Blueprint("examinations_ops", __name__, url_prefix="/examinations")


@bp.route("/")
@login_required
@permission_required("examinations.view")
def index():
    exams = Examination.query.filter_by(is_deleted=False).order_by(Examination.id.desc()).all()
    return render_template("examinations/index.html", exams=exams)


@bp.route("/<int:exam_id>/eligibility", methods=["GET", "POST"])
@login_required
@permission_required("examinations.edit")
def eligibility(exam_id):
    exam = db.session.get(Examination, exam_id)
    if not exam:
        abort(404)
    if request.method == "POST":
        evaluated = 0
        for reg in ExamRegistration.query.filter_by(examination_id=exam_id, is_deleted=False).all():
            result = hall_ticket_eligibility(reg.student_id, exam_id)
            reg.is_eligible = result["eligible"]
            reg.eligibility_notes = "; ".join(result["reasons"])[:255]
            evaluated += 1
        db.session.commit()
        flash(f"Evaluated eligibility for {evaluated} registrations.", "success")
    registrations = ExamRegistration.query.filter_by(examination_id=exam_id, is_deleted=False).all()
    return render_template("examinations/eligibility.html", exam=exam, registrations=registrations)


@bp.route("/hall-tickets")
@login_required
@permission_required("examinations.view")
def hall_tickets():
    exams = Examination.query.filter_by(is_deleted=False).all()
    exam_id = request.args.get("exam_id")
    tickets = []
    if exam_id:
        tickets = HallTicket.query.filter_by(examination_id=int(exam_id), is_deleted=False).all()
    return render_template("examinations/hall_tickets.html", exams=exams,
                           exam_id=int(exam_id) if exam_id else None, tickets=tickets)


@bp.route("/hall-tickets/generate/<int:exam_id>", methods=["POST"])
@login_required
@permission_required("examinations.edit")
def generate_hall_tickets(exam_id):
    count = 0
    for reg in ExamRegistration.query.filter_by(examination_id=exam_id, is_deleted=False).all():
        generate_hall_ticket(reg.student_id, exam_id)
        count += 1
    log_action("generate", "HallTicket", exam_id, f"Generated {count} hall tickets")
    flash(f"Generated {count} hall tickets.", "success")
    return redirect(url_for("examinations_ops.hall_tickets", exam_id=exam_id))


@bp.route("/hall-ticket/<int:ticket_id>")
@login_required
@permission_required("examinations.view")
def hall_ticket(ticket_id):
    ticket = db.session.get(HallTicket, ticket_id)
    if not ticket:
        abort(404)
    subjects = ExamSubject.query.filter_by(examination_id=ticket.examination_id, is_deleted=False).all()
    return render_template("examinations/hall_ticket.html", ticket=ticket, subjects=subjects)


@bp.route("/marks-entry", methods=["GET", "POST"])
@login_required
@permission_required("results.create")
def marks_entry():
    exams = Examination.query.filter_by(is_deleted=False).all()
    exam_id = request.values.get("exam_id")
    subject_id = request.values.get("subject_id")
    assessment = request.values.get("assessment_type", "internal")

    students = []
    if exam_id and subject_id:
        exam = db.session.get(Examination, int(exam_id))
        from app.models.institution import Subject
        subject = db.session.get(Subject, int(subject_id))
        if exam and subject and subject.course_id:
            students = Student.active().filter_by(course_id=subject.course_id).order_by(
                Student.roll_number, Student.full_name).all()

    if request.method == "POST" and request.form.get("save") == "1":
        saved = 0
        max_marks = int(request.form.get("max_marks") or 100)
        for student in students:
            raw = request.form.get(f"marks_{student.id}")
            if raw in (None, ""):
                continue
            mark = Mark.query.filter_by(student_id=student.id, subject_id=int(subject_id),
                                        examination_id=int(exam_id), assessment_type=assessment).first()
            if not mark:
                mark = Mark(student_id=student.id, subject_id=int(subject_id),
                            examination_id=int(exam_id), assessment_type=assessment)
                db.session.add(mark)
            mark.marks_obtained = raw
            mark.max_marks = max_marks
            mark.entered_by_id = current_user().id
            saved += 1
        log_action("create", "Mark", None, f"Entered {saved} marks", commit=False)
        db.session.commit()
        flash(f"Marks saved for {saved} students.", "success")
        return redirect(url_for("examinations_ops.marks_entry", exam_id=exam_id,
                                subject_id=subject_id, assessment_type=assessment))

    existing = {}
    if students:
        for m in Mark.query.filter_by(subject_id=int(subject_id), examination_id=int(exam_id),
                                      assessment_type=assessment, is_deleted=False).all():
            existing[m.student_id] = m.marks_obtained
    subjects = []
    if exam_id:
        exam = db.session.get(Examination, int(exam_id))
        subjects = [es.subject for es in ExamSubject.query.filter_by(examination_id=exam.id, is_deleted=False).all()]
    return render_template("examinations/marks_entry.html", exams=exams, exam_id=exam_id,
                           subjects=subjects, subject_id=subject_id, assessment=assessment,
                           students=students, existing=existing)


@bp.route("/results/<int:exam_id>", methods=["GET", "POST"])
@login_required
@permission_required("results.view")
def results(exam_id):
    exam = db.session.get(Examination, exam_id)
    if not exam:
        abort(404)
    if request.method == "POST":
        # recompute + publish
        regs = ExamRegistration.query.filter_by(examination_id=exam_id, is_deleted=False).all()
        for reg in regs:
            for es in ExamSubject.query.filter_by(examination_id=exam_id, is_deleted=False).all():
                compute_result(reg.student_id, es.subject_id, exam_id)
        emit("publish_results", {"examination_id": exam_id})
        exam.is_published = True
        db.session.commit()
        flash("Results computed and published.", "success")
        return redirect(url_for("examinations_ops.results", exam_id=exam_id))

    result_rows = Result.query.filter_by(examination_id=exam_id, is_deleted=False).all()
    passed = sum(1 for r in result_rows if r.is_pass)
    pass_pct = round(passed / len(result_rows) * 100, 2) if result_rows else 0
    return render_template("examinations/results.html", exam=exam, results=result_rows,
                           pass_pct=pass_pct)


@bp.route("/ai-evaluator", methods=["GET", "POST"])
@login_required
@permission_required("examinations.view")
def ai_evaluator():
    """Local DL & NLP Exam Answer Evaluator."""
    import json
    from sqlalchemy import func
    from app.core.exam_evaluator import LocalExamEvaluator
    from app.models.campus_apps import AutomatedExamEvaluation, ExamModelAnswer
    from app.models.institution import Subject

    exams = Examination.query.filter_by(is_deleted=False).all()
    subjects = Subject.active().all()
    students = Student.active().limit(50).all()

    exam_id = request.values.get("exam_id")
    subject_id = request.values.get("subject_id")
    student_id = request.values.get("student_id")

    selected_exam = db.session.get(Examination, int(exam_id)) if exam_id else (exams[0] if exams else None)
    selected_subject = db.session.get(Subject, int(subject_id)) if subject_id else (subjects[0] if subjects else None)
    selected_student = db.session.get(Student, int(student_id)) if student_id else (students[0] if students else None)

    if request.method == "POST":
        action = request.form.get("action")
        if action == "save_model_answer":
            q_num = request.form.get("question_number", "Q1")
            q_text = request.form.get("question_text", "")
            m_ans = request.form.get("model_answer", "")
            max_m = float(request.form.get("max_marks", 10.0))
            k_concepts = request.form.get("key_concepts", "")

            ma = ExamModelAnswer.query.filter_by(
                examination_id=selected_exam.id,
                subject_id=selected_subject.id,
                question_number=q_num,
                is_deleted=False,
            ).first()

            if not ma:
                ma = ExamModelAnswer(
                    examination_id=selected_exam.id,
                    subject_id=selected_subject.id,
                    question_number=q_num,
                )
                db.session.add(ma)

            ma.question_text = q_text
            ma.model_answer = m_ans
            ma.max_marks = max_m
            ma.key_concepts = k_concepts
            db.session.commit()
            flash(f"Model Answer Key for {q_num} saved successfully.", "success")

        elif action == "evaluate_answer":
            q_num = request.form.get("question_number", "Q1")
            student_ans = request.form.get("student_answer", "")

            ma = ExamModelAnswer.query.filter_by(
                examination_id=selected_exam.id,
                subject_id=selected_subject.id,
                question_number=q_num,
                is_deleted=False,
            ).first()

            if not ma:
                flash(f"Please define a Model Answer for {q_num} before evaluating.", "danger")
            else:
                evaluator = LocalExamEvaluator(use_ollama_enhancement=True)
                res = evaluator.evaluate_answer(
                    question_text=ma.question_text,
                    model_answer=ma.model_answer,
                    student_answer=student_ans,
                    max_marks=float(ma.max_marks or 10.0),
                    key_concepts=ma.key_concepts or "",
                    semantic_weight=float(ma.semantic_weight or 0.6),
                    keyword_weight=float(ma.keyword_weight or 0.4),
                )

                eval_rec = AutomatedExamEvaluation(
                    examination_id=selected_exam.id,
                    subject_id=selected_subject.id,
                    student_id=selected_student.id,
                    question_number=q_num,
                    student_answer=student_ans,
                    marks_awarded=res["marks_awarded"],
                    max_marks=res["max_marks"],
                    semantic_similarity=res["semantic_similarity"],
                    keyword_coverage=res["keyword_coverage"],
                    matched_keywords=json.dumps(res["matched_keywords"]),
                    missing_keywords=json.dumps(res["missing_keywords"]),
                    feedback=res["feedback"],
                    evaluator_engine=res["evaluator_engine"],
                    confidence_score=res["confidence_score"],
                    is_verified_by_examiner=True,
                    verified_by_user_id=current_user().id,
                )
                db.session.add(eval_rec)

                # Optionally sync into Mark table
                if request.form.get("update_marks_table") == "on":
                    m_record = Mark.query.filter_by(
                        student_id=selected_student.id,
                        subject_id=selected_subject.id,
                        examination_id=selected_exam.id,
                        assessment_type="external",
                    ).first()
                    if not m_record:
                        m_record = Mark(
                            student_id=selected_student.id,
                            subject_id=selected_subject.id,
                            examination_id=selected_exam.id,
                            assessment_type="external",
                            max_marks=100,
                        )
                        db.session.add(m_record)
                    existing_sum = db.session.query(
                        func.coalesce(func.sum(AutomatedExamEvaluation.marks_awarded), 0)
                    ).filter_by(
                        student_id=selected_student.id,
                        subject_id=selected_subject.id,
                        examination_id=selected_exam.id,
                    ).scalar() or 0
                    m_record.marks_obtained = round(float(existing_sum) + res["marks_awarded"], 1)

                db.session.commit()
                flash(f"Evaluated {q_num}: Awarded {res['marks_awarded']}/{res['max_marks']} marks (Similarity: {int(res['semantic_similarity']*100)}%).", "success")

        elif action == "batch_evaluate":
            q_num = request.form.get("question_number", "Q1")
            ma = ExamModelAnswer.query.filter_by(
                examination_id=selected_exam.id,
                subject_id=selected_subject.id,
                question_number=q_num,
                is_deleted=False,
            ).first()

            if not ma:
                flash(f"Please define a Model Answer for {q_num} before running batch evaluation.", "danger")
            else:
                evaluator = LocalExamEvaluator(use_ollama_enhancement=False)
                # Gather recent student evaluations or submissions
                eval_records = AutomatedExamEvaluation.query.filter_by(
                    examination_id=selected_exam.id,
                    subject_id=selected_subject.id,
                    question_number=q_num,
                    is_deleted=False,
                ).all()

                submissions_list = []
                for er in eval_records:
                    submissions_list.append({
                        "student_id": er.student_id,
                        "student_name": er.student.full_name if er.student else f"Student {er.student_id}",
                        "student_answer": er.student_answer,
                    })

                if not submissions_list and selected_student:
                    # Provide demo submission batch if empty
                    submissions_list = [
                        {"student_id": selected_student.id, "student_name": selected_student.full_name, "student_answer": ma.model_answer[:200]},
                    ]

                batch_res = evaluator.evaluate_batch(
                    question_text=ma.question_text,
                    model_answer=ma.model_answer,
                    submissions=submissions_list,
                    max_marks=float(ma.max_marks or 10.0),
                    key_concepts=ma.key_concepts or "",
                    detect_collusion=True,
                )
                flash(f"Batch Evaluation Complete: {batch_res['total_submissions']} student papers scored (Mean: {batch_res['mean_score']}/{ma.max_marks}, Pass Rate: {batch_res['pass_percentage']}%).", "success")
                if batch_res.get("collusion_alerts"):
                    flash(f"⚠️ {len(batch_res['collusion_alerts'])} potential collusion / text similarity pair(s) flagged!", "warning")

        return redirect(url_for(
            "examinations_ops.ai_evaluator",
            exam_id=selected_exam.id if selected_exam else None,
            subject_id=selected_subject.id if selected_subject else None,
            student_id=selected_student.id if selected_student else None,
        ))

    # Fetch existing model answers & evaluations
    model_answers = []
    evaluations = []
    batch_stats = None
    collusion_alerts = []

    if selected_exam and selected_subject:
        model_answers = ExamModelAnswer.query.filter_by(
            examination_id=selected_exam.id, subject_id=selected_subject.id, is_deleted=False
        ).all()
        if selected_student:
            evaluations = AutomatedExamEvaluation.query.filter_by(
                examination_id=selected_exam.id,
                subject_id=selected_subject.id,
                student_id=selected_student.id,
                is_deleted=False,
            ).order_by(AutomatedExamEvaluation.id.desc()).all()

        # Compute cohort batch summary if evaluations exist
        all_q_evals = AutomatedExamEvaluation.query.filter_by(
            examination_id=selected_exam.id,
            subject_id=selected_subject.id,
            is_deleted=False,
        ).all()
        if all_q_evals and model_answers:
            first_ma = model_answers[0]
            subs = [{
                "student_id": ev.student_id,
                "student_name": ev.student.full_name if ev.student else f"Student {ev.student_id}",
                "student_answer": ev.student_answer,
            } for ev in all_q_evals]
            evaluator = LocalExamEvaluator(use_ollama_enhancement=False)
            batch_stats = evaluator.evaluate_batch(
                question_text=first_ma.question_text,
                model_answer=first_ma.model_answer,
                submissions=subs,
                max_marks=float(first_ma.max_marks or 10.0),
                key_concepts=first_ma.key_concepts or "",
                detect_collusion=True,
            )
            collusion_alerts = batch_stats.get("collusion_alerts", [])

    return render_template(
        "examinations/ai_evaluator.html",
        exams=exams,
        subjects=subjects,
        students=students,
        selected_exam=selected_exam,
        selected_subject=selected_subject,
        selected_student=selected_student,
        model_answers=model_answers,
        evaluations=evaluations,
        batch_stats=batch_stats,
        collusion_alerts=collusion_alerts,
    )
