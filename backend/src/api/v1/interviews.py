import random
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from src.api.deps import get_db, get_current_active_user
from src.core.audit import log_audit
from src.core.scoring import evaluate_interview_answer, generate_interview_report_data
from src.models.business import (
    InterviewSession,
    InterviewAnswer,
    Question,
    Report,
    ReportDimension,
)
from src.models.user import User as UserModel
from src.schemas.interview import (
    StartInterviewRequest,
    InterviewSessionDetail,
    InterviewAnswerSubmit,
    InterviewAnswerOut,
    PaginatedSessions,
    ReportSummaryOut,
    QuestionOut,
)

router = APIRouter()


def _select_questions_for_session(
    db: Session, mode: str, difficulty: str, job_title: str, count: int
) -> List[Question]:
    normalized_mode = mode if mode in ("technical", "behavioral", "pressure") else "technical"
    query = db.query(Question).filter(Question.question_type == normalized_mode)
    if normalized_mode == "technical" and job_title:
        query = query.filter(Question.job_category == job_title)
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)

    picked = query.all()
    if len(picked) < count:
        relaxed = db.query(Question).filter(Question.question_type == normalized_mode)
        if normalized_mode == "technical" and job_title:
            relaxed = relaxed.filter(Question.job_category == job_title)
        ids = {q.id for q in picked}
        picked.extend([q for q in relaxed.all() if q.id not in ids])

    if len(picked) < count:
        ids = {q.id for q in picked}
        picked.extend([q for q in db.query(Question).all() if q.id not in ids])

    random.shuffle(picked)
    return picked[:count]


def _build_session_detail(db: Session, session: InterviewSession) -> InterviewSessionDetail:
    q_ids = session.question_ids or []
    questions: List[Question] = []
    if q_ids:
        q_map = {q.id: q for q in db.query(Question).filter(Question.id.in_(q_ids)).all()}
        questions = [q_map[qid] for qid in q_ids if qid in q_map]

    return InterviewSessionDetail(
        id=session.id,
        candidate_id=session.candidate_id,
        config_id=session.config_id,
        strategy_id=session.strategy_id,
        mode=session.mode or "technical",
        difficulty=session.difficulty or "medium",
        language=session.language or "zh",
        job_title=session.job_title or "frontend",
        company=session.company or "面面俱到 AI 模拟面试",
        status=session.status or "in_progress",
        score=session.score,
        feedback=session.feedback,
        total_duration_seconds=session.total_duration_seconds or 0,
        start_time=session.start_time,
        end_time=session.end_time,
        created_at=session.created_at,
        questions=[QuestionOut.model_validate(q) for q in questions],
        answers=[InterviewAnswerOut.model_validate(a) for a in (session.answers or [])],
        has_report=session.report is not None,
    )


@router.post("", response_model=InterviewSessionDetail)
def create_interview_session(
    request: Request,
    payload: StartInterviewRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    selected_questions = _select_questions_for_session(
        db=db,
        mode=payload.mode,
        difficulty=payload.difficulty,
        job_title=payload.job_title,
        count=payload.count,
    )

    session = InterviewSession(
        candidate_id=current_user.id,
        config_id=payload.config_id,
        strategy_id=payload.strategy_id,
        mode=payload.mode,
        difficulty=payload.difficulty,
        language=payload.language,
        job_title=payload.job_title,
        company=payload.company or "面面俱到 AI 模拟面试",
        question_ids=[q.id for q in selected_questions],
        status="in_progress",
        start_time=datetime.now(timezone.utc),
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    log_audit(
        db,
        action="start_interview",
        resource=f"interview_session:{session.id}",
        user_id=current_user.id,
        request=request,
        details={"mode": payload.mode, "job_title": payload.job_title, "difficulty": payload.difficulty},
    )
    return _build_session_detail(db, session)


@router.post("/{session_id}/answers", response_model=InterviewAnswerOut)
def submit_interview_answer(
    session_id: int,
    payload: InterviewAnswerSubmit,
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="面试会话不存在")
    if session.status == "completed":
        raise HTTPException(status_code=400, detail="该面试会话已结束")

    question_obj: Optional[Question] = None
    if payload.question_id is not None:
        question_obj = db.query(Question).filter(Question.id == payload.question_id).first()

    q_text = payload.question_text or (question_obj.content if question_obj else "面试问题")
    eval_res = evaluate_interview_answer(
        question_text=q_text,
        answer=payload.answer,
        standard_answer=question_obj.standard_answer if question_obj else "",
        tags=question_obj.tags if question_obj else [],
        question_type=question_obj.question_type if question_obj else session.mode,
        difficulty=question_obj.difficulty if question_obj else session.difficulty,
        duration_seconds=payload.duration_seconds,
    )

    answer_obj = InterviewAnswer(
        session_id=session.id,
        question_id=question_obj.id if question_obj else None,
        question_text=q_text,
        answer=payload.answer,
        score=eval_res["score"],
        feedback=eval_res["feedback"],
        keywords_matched=eval_res["keywords_matched"],
        duration_seconds=payload.duration_seconds,
    )
    session.total_duration_seconds = (session.total_duration_seconds or 0) + payload.duration_seconds
    db.add(answer_obj)
    db.commit()
    db.refresh(answer_obj)

    log_audit(
        db,
        action="submit_answer",
        resource=f"interview_session:{session.id}",
        user_id=current_user.id,
        request=request,
        details={"question_id": answer_obj.question_id, "score": answer_obj.score},
    )

    out = InterviewAnswerOut.model_validate(answer_obj)
    out.fluency_score = eval_res["fluency_score"]
    out.logic_score = eval_res["logic_score"]
    return out


@router.post("/{session_id}/complete", response_model=ReportSummaryOut)
def complete_interview_session(
    session_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="面试会话不存在")

    # Idempotent if report already generated
    if session.report is not None:
        return session.report

    answers_payload = [
        {"question_text": a.question_text, "answer": a.answer, "score": a.score}
        for a in (session.answers or [])
    ]
    report_data = generate_interview_report_data(
        job_title=session.job_title or "frontend",
        mode=session.mode or "technical",
        answers=answers_payload,
    )

    now = datetime.now(timezone.utc)
    session.status = "completed"
    session.end_time = now
    session.score = report_data["overall_score"]
    session.feedback = report_data["summary"]
    if not session.total_duration_seconds and session.start_time:
        start = session.start_time
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        session.total_duration_seconds = max(1, int((now - start).total_seconds()))

    report = Report(
        session_id=session.id,
        user_id=current_user.id,
        job_title=report_data["job_title"],
        mode=report_data["mode"],
        overall_score=report_data["overall_score"],
        technical_score=report_data["technical_score"],
        behavioral_score=report_data["behavioral_score"],
        communication_score=report_data["communication_score"],
        problem_solving_score=report_data["problem_solving_score"],
        percentile=report_data["percentile"],
        ranking=report_data["ranking"],
        summary=report_data["summary"],
        strengths=report_data["strengths"],
        weaknesses=report_data["weaknesses"],
        suggestions=report_data["suggestions"],
    )
    db.add(report)
    db.flush()

    for dim in report_data["dimensions"]:
        db.add(
            ReportDimension(
                report_id=report.id,
                name=dim["name"],
                score=dim["score"],
                comment=dim["comment"],
            )
        )

    db.commit()
    db.refresh(report)

    log_audit(
        db,
        action="complete_interview",
        resource=f"report:{report.id}",
        user_id=current_user.id,
        request=request,
        details={"session_id": session.id, "overall_score": report.overall_score},
    )
    return report


@router.get("", response_model=PaginatedSessions)
def list_user_interview_sessions(
    status: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(InterviewSession).filter(InterviewSession.candidate_id == current_user.id)
    if status and status != "all":
        query = query.filter(InterviewSession.status == status)
    total = query.count()
    sessions = (
        query.order_by(InterviewSession.created_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return PaginatedSessions(
        items=[_build_session_detail(db, s) for s in sessions],
        total=total,
        page=page,
        size=size,
    )


@router.get("/{session_id}", response_model=InterviewSessionDetail)
def get_interview_session_detail(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="面试会话不存在")
    return _build_session_detail(db, session)
