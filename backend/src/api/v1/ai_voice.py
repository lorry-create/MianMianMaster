"""AI Voice Interview API routes: start/resume, SSE audio chat, text-to-voice clone, voice summary."""

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from src.api.deps import get_current_active_user, get_db
from src.core.ai_interview import llms, planner, voice_engine
from src.models.business import InterviewMessage, InterviewSession
from src.models.extended import Resume
from src.models.user import User as UserModel
from src.schemas.ai_interview import (
    AIVoiceChatRequest,
    AIVoiceCloneRequest,
    AIVoiceStartRequest,
    AIVoiceStartResponse,
    AIVoiceSummaryRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def _to_api_config_dict(cfg) -> Optional[Dict[str, Any]]:
    return cfg.model_dump() if cfg is not None else None


def _derive_title(job_title: str, job_description: str, round_index: int) -> str:
    raw = (job_title or "").strip()
    if not raw and job_description:
        raw = job_description.strip().splitlines()[0].replace("【岗位名称】", "").strip()
    if not raw:
        raw = "AI 语音面试"
    summary = raw[:16] + "..." if len(raw) > 16 else raw
    return f"{summary} - 第{round_index}轮 (语音)"


def _clone_text_to_voice(
    db: Session,
    source: InterviewSession,
    user_id: int,
    max_questions: Optional[int] = None,
) -> InterviewSession:
    now = datetime.now(timezone.utc)
    cloned = InterviewSession(
        candidate_id=user_id,
        session_type="ai_voice",
        mode="voice",
        title=f"{(source.title or 'AI 模拟面试').replace(' (语音)', '')} (语音)",
        job_title=source.job_title or "AI 语音面试",
        company=source.company or "面面俱到 AI 模拟面试",
        company_info=source.company_info or "",
        resume_id=source.resume_id,
        resume_filename=source.resume_filename,
        resume_content=source.resume_content,
        job_description=source.job_description,
        interviewer_personality=source.interviewer_personality or "friendly",
        interview_plan=source.interview_plan,
        question_count=source.question_count or 0,
        max_questions=max_questions or source.max_questions or 5,
        status="active",
        series_id=source.series_id or str(uuid.uuid4()),
        round_index=source.round_index or 1,
        round_type=source.round_type or "tech_initial",
        parent_session_id=source.id,
        start_time=now,
        updated_at=now,
    )
    db.add(cloned)
    db.flush()

    for m in source.messages or []:
        db.add(
            InterviewMessage(
                session_id=cloned.id,
                role=m.role,
                content=m.content,
                question_index=m.question_index,
                audio_url=m.audio_url,
            )
        )
    db.commit()
    db.refresh(cloned)
    return cloned


@router.post("/start", response_model=AIVoiceStartResponse)
async def start_voice_interview(
    payload: AIVoiceStartRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    api_config = _to_api_config_dict(payload.api_config)
    try:
        llms.resolve_channel_config(api_config, "voice")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    session: Optional[InterviewSession] = None
    is_switching_from_text = False

    if payload.session_id is not None:
        session = (
            db.query(InterviewSession)
            .filter(InterviewSession.id == payload.session_id, InterviewSession.candidate_id == current_user.id)
            .first()
        )
        if session and session.session_type == "ai_text":
            is_switching_from_text = True
            session = _clone_text_to_voice(db, session, current_user.id, payload.max_questions)

    if session is None:
        resume_text = (payload.resume_context or "").strip()
        resume_filename = payload.resume_filename
        if not resume_text and payload.resume_id:
            res_row = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
            if res_row:
                resume_text = res_row.extracted_text or res_row.summary or ""
                resume_filename = resume_filename or res_row.filename

        now = datetime.now(timezone.utc)
        title = _derive_title(payload.job_title, payload.job_description, 1)
        session = InterviewSession(
            candidate_id=current_user.id,
            session_type="ai_voice",
            mode="voice",
            title=title,
            job_title=payload.job_title or title.split(" - ")[0],
            company=payload.company_info or "面面俱到 AI 模拟面试",
            company_info=payload.company_info or "",
            resume_id=payload.resume_id,
            resume_filename=resume_filename,
            resume_content=resume_text,
            job_description=payload.job_description,
            interviewer_personality=payload.interviewer_personality,
            question_count=0,
            max_questions=payload.max_questions,
            status="active",
            series_id=str(uuid.uuid4()),
            round_index=1,
            round_type="tech_initial",
            start_time=now,
            updated_at=now,
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    # Ensure interview plan exists
    interview_plan: List[Dict[str, Any]] = session.interview_plan if isinstance(session.interview_plan, list) else []
    if not interview_plan:
        round_type_map = {
            "tech_initial": "voice_default",
            "tech_deep": "tech_deep",
            "hr_comprehensive": "hr_comprehensive",
        }
        v_round_type = round_type_map.get(session.round_type or "tech_initial", "voice_default")
        prev_profile = None
        prev_questions: List[str] = []
        if (session.round_index or 1) > 1 and session.parent_session_id:
            parent = db.query(InterviewSession).filter(InterviewSession.id == session.parent_session_id).first()
            if parent:
                prev_profile = parent.candidate_profile
                if isinstance(parent.interview_plan, list):
                    prev_questions = [q.get("content", "") for q in parent.interview_plan if isinstance(q, dict)]

        interview_plan = await planner.generate_interview_plan(
            resume=session.resume_content or "",
            job_description=session.job_description or session.job_title or "",
            company_info=session.company_info or "",
            max_questions=session.max_questions or 5,
            api_config=api_config,
            round_type=v_round_type,
            round_index=session.round_index or 1,
            previous_profile=prev_profile,
            previous_questions=prev_questions,
            session_id=session.id,
            save_to_db=True,
            generate_hints=False,
        )

    history = [
        {
            "role": m.role,
            "content": m.content,
            "audio_url": m.audio_url,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in (session.messages or [])
        if m.role != "system" and m.content
    ]

    round_index = session.round_index or 1
    current_q_idx = session.question_count or 0
    first_q = interview_plan[current_q_idx].get("content") if current_q_idx < len(interview_plan) else None
    system_prompt = voice_engine.build_voice_system_prompt(
        interview_plan,
        current_q_idx=current_q_idx,
        personality=session.interviewer_personality or "friendly",
    )

    if not is_switching_from_text and len(history) > 0:
        return AIVoiceStartResponse(
            success=True,
            session_id=session.id,
            title=session.title or "",
            system_prompt=system_prompt,
            first_question=history[-1]["content"],
            greeting_text=None,
            history=history,
            round_index=round_index,
            question_count=current_q_idx,
            max_questions=session.max_questions or 5,
        )

    if is_switching_from_text:
        opening_text = "好的，我们切换到语音模式继续面试。接下来请回答：" + (first_q or "请继续分享你的想法。")
    else:
        opening_text = voice_engine.get_opening_message(first_q, round_index)

    return AIVoiceStartResponse(
        success=True,
        session_id=session.id,
        title=session.title or "",
        system_prompt=system_prompt,
        first_question=opening_text,
        greeting_text=opening_text,
        history=history,
        round_index=round_index,
        question_count=current_q_idx,
        max_questions=session.max_questions or 5,
    )


@router.post("/chat")
async def voice_chat_stream(
    payload: AIVoiceChatRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    sess = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == payload.session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="语音面试会话不存在")

    api_config = _to_api_config_dict(payload.api_config)
    if payload.is_greeting:
        gen = voice_engine.stream_voice_greeting(
            session_id=sess.id,
            greeting_text=payload.message or "你好，我是你的 AI 语音面试官，请开始自我介绍。",
            api_config=api_config,
        )
    else:
        gen = voice_engine.stream_voice_chat(
            session_id=sess.id,
            history=payload.history,
            audio_base64=payload.audio,
            text_message=payload.message,
            api_config=api_config,
            audio_id=payload.audio_id,
        )

    return StreamingResponse(
        gen,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/clone")
def clone_text_session_to_voice(
    payload: AIVoiceCloneRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    source = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == payload.source_session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not source:
        raise HTTPException(status_code=404, detail="源面试会话不存在")

    cloned = _clone_text_to_voice(db, source, current_user.id, payload.max_questions)
    return {"success": True, "new_session_id": cloned.id}


@router.post("/summary")
async def voice_summary_stream(
    payload: AIVoiceSummaryRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    sess = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == payload.session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="语音面试会话不存在")

    gen = voice_engine.stream_voice_summary(
        session_id=sess.id,
        api_config=_to_api_config_dict(payload.api_config),
    )
    return StreamingResponse(
        gen,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
