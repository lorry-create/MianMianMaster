from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from src.api.deps import get_db, get_current_active_user
from src.models.business import Report, InterviewSession
from src.models.user import User as UserModel
from src.schemas.interview import (
    ReportDetailOut,
    ReportSummaryOut,
    ReportDimensionOut,
    InterviewAnswerOut,
    PaginatedReports,
)

router = APIRouter()


@router.get("", response_model=PaginatedReports)
def list_reports(
    job: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(Report).filter(Report.user_id == current_user.id)
    if job:
        query = query.filter(Report.job_title.contains(job))
    total = query.count()
    items = (
        query.order_by(Report.created_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return PaginatedReports(
        items=[ReportSummaryOut.model_validate(r) for r in items],
        total=total,
        page=page,
        size=size,
    )


@router.get("/{session_id}", response_model=ReportDetailOut)
def get_report_by_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    report = (
        db.query(Report)
        .filter(Report.session_id == session_id, Report.user_id == current_user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="未找到对应的面试报告")

    session: Optional[InterviewSession] = report.session
    answers = session.answers if session else []

    return ReportDetailOut(
        id=report.id,
        session_id=report.session_id,
        user_id=report.user_id,
        job_title=report.job_title,
        mode=report.mode,
        overall_score=report.overall_score,
        technical_score=report.technical_score,
        behavioral_score=report.behavioral_score,
        communication_score=report.communication_score,
        problem_solving_score=report.problem_solving_score,
        percentile=report.percentile,
        ranking=report.ranking,
        summary=report.summary,
        strengths=report.strengths or [],
        weaknesses=report.weaknesses or [],
        suggestions=report.suggestions or [],
        dimensions=[ReportDimensionOut.model_validate(d) for d in (report.dimensions or [])],
        created_at=report.created_at,
        candidate_name=current_user.name or current_user.username,
        interview_time=session.start_time if session else report.created_at,
        duration_seconds=session.total_duration_seconds if session else 0,
        answers=[InterviewAnswerOut.model_validate(a) for a in answers],
    )


@router.get("/{session_id}/export")
def export_report_markdown(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    detail = get_report_by_session(session_id=session_id, db=db, current_user=current_user)
    lines = [
        f"# 面面俱到 AI 面试评估报告 - {detail.job_title}",
        "",
        f"- 候选人：{detail.candidate_name}",
        f"- 面试模式：{detail.mode}",
        f"- 综合评分：{detail.overall_score} 分（{detail.ranking}）",
        f"- 技术能力：{detail.technical_score} | 行为能力：{detail.behavioral_score} | 沟通能力：{detail.communication_score} | 问题解决：{detail.problem_solving_score}",
        "",
        "## 综合总结",
        detail.summary,
        "",
        "## 能力维度明细",
        *[f"- {d.name}：{d.score} 分（{d.comment}）" for d in detail.dimensions],
        "",
        "## 核心优势",
        *[f"- {s}" for s in detail.strengths],
        "",
        "## 改进空间",
        *[f"- {w}" for w in detail.weaknesses],
        "",
        "## 提升建议",
        *[f"- {sg}" for sg in detail.suggestions],
        "",
        "## 逐题作答点评",
    ]
    for idx, ans in enumerate(detail.answers, start=1):
        lines.extend([
            f"### Q{idx}: {ans.question_text}（{ans.score}分）",
            f"- 你的回答：{ans.answer or '（未作答）'}",
            f"- AI 点评：{ans.feedback}",
            "",
        ])

    content = "\n".join(lines)
    return PlainTextResponse(
        content=content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="interview-report-{session_id}.md"'},
    )
