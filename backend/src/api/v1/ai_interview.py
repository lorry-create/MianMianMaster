"""AI Interview Agent API routes: config validation, session lifecycle, SSE streaming, hints, rollback, multi-round & profiling."""

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from src.api.deps import get_current_active_user, get_db
from src.core.ai_interview import analysis, graph as graph_mod, llms
from src.core.audit import log_audit
from src.db.database import SessionLocal
from src.models.business import InterviewMessage, InterviewSession, UserAbilityProfile
from src.models.extended import Resume
from src.models.user import User as UserModel
from src.schemas.ai_interview import (
    AIChatStreamRequest,
    AIInterviewStartRequest,
    AIInterviewStartResponse,
    AIRollbackRequest,
    AISessionDetailOut,
    AISessionSummaryOut,
    AISessionUpdateRequest,
    ApiConfigStatusOut,
    ApiConfigValidateRequest,
    InterviewMessageOut,
    NextRoundRequest,
    OverallProfileGenerateRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def _to_api_config_dict(cfg) -> Optional[Dict[str, Any]]:
    return cfg.model_dump() if cfg is not None else None


def _build_session_summary(s: InterviewSession) -> AISessionSummaryOut:
    return AISessionSummaryOut(
        id=s.id,
        title=s.title or f"{s.job_title or 'AI 模拟面试'} - 第{s.round_index or 1}轮",
        session_type=s.session_type or "ai_text",
        mode=s.mode or "mock",
        status=s.status or "active",
        pinned=bool(s.pinned),
        job_title=s.job_title or "",
        company_info=s.company_info or s.company,
        interviewer_personality=s.interviewer_personality or "friendly",
        question_count=s.question_count or 0,
        max_questions=s.max_questions or 5,
        round_index=s.round_index or 1,
        round_type=s.round_type or "tech_initial",
        series_id=s.series_id,
        parent_session_id=s.parent_session_id,
        score=s.score,
        has_profile=bool(s.candidate_profile),
        has_report=s.report is not None,
        created_at=s.created_at,
        updated_at=s.updated_at or s.created_at,
    )


def _build_session_detail(s: InterviewSession) -> AISessionDetailOut:
    base = _build_session_summary(s).model_dump()
    return AISessionDetailOut(
        **base,
        resume_id=s.resume_id,
        resume_filename=s.resume_filename,
        resume_content=s.resume_content,
        job_description=s.job_description,
        interview_plan=s.interview_plan if isinstance(s.interview_plan, list) else [],
        candidate_profile=s.candidate_profile if isinstance(s.candidate_profile, dict) else None,
        messages=[InterviewMessageOut.model_validate(m) for m in (s.messages or [])],
    )


def _derive_title(job_title: str, job_description: str, round_index: int) -> str:
    raw = (job_title or "").strip()
    if not raw and job_description:
        first_line = job_description.strip().splitlines()[0]
        raw = first_line.replace("【岗位名称】", "").strip()
    if not raw:
        raw = "AI 模拟面试"
    summary = raw[:18] + "..." if len(raw) > 18 else raw
    return f"{summary} - 第{round_index}轮"


def _friendly_llm_error(err: Exception) -> str:
    msg = str(err)
    low = msg.lower()
    if "401" in low or "unauthorized" in low or "invalid api key" in low or "authentication" in low:
        return "API Key 无效，请在「AI 模型设置」中检查密钥"
    if "404" in low or ("model" in low and "not" in low):
        return "模型不存在或 Base URL 地址错误，请检查配置"
    if "timeout" in low or "timed out" in low:
        return "大模型服务连接超时，请检查网络或接口地址"
    if "429" in low or "rate limit" in low:
        return "大模型请求过于频繁，请稍后重试"
    if "quota" in low or "balance" in low or "insufficient" in low:
        return "API 账户余额或配额不足，请充值后重试"
    return msg[:180]


# ============================================================================
# Model Configuration Endpoints
# ============================================================================


@router.get("/config/status", response_model=ApiConfigStatusOut)
def get_llm_config_status(current_user: UserModel = Depends(get_current_active_user)):
    """Check whether server-side default LLM channels are configured."""
    return ApiConfigStatusOut(**llms.get_server_llm_status())


@router.post("/config/validate")
async def validate_api_config(
    payload: ApiConfigValidateRequest,
    current_user: UserModel = Depends(get_current_active_user),
):
    """Validate user-provided LLM API key / base_url / model."""
    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            temperature=0,
            max_tokens=16,
            model=payload.model,
            api_key=payload.api_key,
            base_url=payload.base_url,
            timeout=12,
        )
        await llm.ainvoke("Say OK")
        return {"success": True, "message": f"连接成功！模型 {payload.model} 可用。"}
    except Exception as e:
        return {"success": False, "message": _friendly_llm_error(e)}


# ============================================================================
# Session CRUD & Multi-Round Endpoints
# ============================================================================


@router.get("/sessions", response_model=List[AISessionSummaryOut])
def list_ai_sessions(
    status: Optional[str] = Query(default=None),
    session_type: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(InterviewSession).filter(
        InterviewSession.candidate_id == current_user.id,
        InterviewSession.session_type.in_(["ai_text", "ai_voice"]),
    )
    if status and status != "all":
        query = query.filter(InterviewSession.status == status)
    if session_type in ("ai_text", "ai_voice"):
        query = query.filter(InterviewSession.session_type == session_type)

    rows = (
        query.order_by(
            InterviewSession.pinned.desc(),
            InterviewSession.updated_at.desc(),
            InterviewSession.id.desc(),
        )
        .limit(limit)
        .all()
    )
    return [_build_session_summary(s) for s in rows]


@router.get("/sessions/{session_id}", response_model=AISessionDetailOut)
def get_ai_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    sess = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="AI 面试会话不存在")
    return _build_session_detail(sess)


@router.patch("/sessions/{session_id}", response_model=AISessionSummaryOut)
def update_ai_session(
    session_id: int,
    payload: AISessionUpdateRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    sess = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="AI 面试会话不存在")

    if payload.title is not None:
        sess.title = payload.title.strip()[:120]
    if payload.status is not None:
        sess.status = payload.status
    if payload.pinned is not None:
        sess.pinned = payload.pinned
    sess.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(sess)
    return _build_session_summary(sess)


@router.delete("/sessions/{session_id}")
def delete_ai_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    sess = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="AI 面试会话不存在")

    # Clear child parent references before deleting
    db.query(InterviewSession).filter(InterviewSession.parent_session_id == session_id).update(
        {"parent_session_id": None}
    )
    db.delete(sess)
    db.commit()
    return {"success": True, "message": "会话已删除"}


@router.post("/sessions/{session_id}/next-round", response_model=AISessionDetailOut)
def create_next_round(
    session_id: int,
    payload: NextRoundRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    parent = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not parent:
        raise HTTPException(status_code=404, detail="上一轮面试会话不存在")
    if parent.status != "completed":
        raise HTTPException(status_code=400, detail="请先完成当前轮次面试后再开启下一轮")

    next_round_idx = (parent.round_index or 1) + 1
    if next_round_idx > 3:
        raise HTTPException(status_code=400, detail="已完成全部 3 轮递进面试")

    round_type_map = {1: "tech_initial", 2: "tech_deep", 3: "hr_comprehensive"}
    next_round_type = round_type_map.get(next_round_idx, "hr_comprehensive")

    series_id = parent.series_id
    if not series_id:
        series_id = str(uuid.uuid4())
        parent.series_id = series_id

    now = datetime.now(timezone.utc)
    child = InterviewSession(
        candidate_id=current_user.id,
        session_type=parent.session_type or "ai_text",
        mode=parent.mode or "mock",
        title=_derive_title(parent.job_title or "", parent.job_description or "", next_round_idx),
        job_title=parent.job_title or "AI 模拟面试",
        company=parent.company_info or parent.company or "面面俱到 AI 模拟面试",
        company_info=parent.company_info or "",
        resume_id=parent.resume_id,
        resume_filename=parent.resume_filename,
        resume_content=parent.resume_content,
        job_description=parent.job_description,
        interviewer_personality=parent.interviewer_personality or "friendly",
        question_count=0,
        max_questions=payload.max_questions,
        status="active",
        series_id=series_id,
        round_index=next_round_idx,
        round_type=next_round_type,
        parent_session_id=parent.id,
        start_time=now,
        updated_at=now,
    )
    db.add(child)
    db.commit()
    db.refresh(child)
    return _build_session_detail(child)


# ============================================================================
# Text Interview Start & SSE Stream
# ============================================================================


@router.post("/start", response_model=AIInterviewStartResponse)
async def start_ai_interview(
    request: Request,
    payload: AIInterviewStartRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    """Create (or hydrate next-round) AI interview session, plan questions, and return opening question."""
    api_config = _to_api_config_dict(payload.api_config)

    # Validate LLM availability upfront before mutating DB
    try:
        llms.resolve_channel_config(api_config, "smart")
        llms.resolve_channel_config(api_config, "fast")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    created_new = False
    session: Optional[InterviewSession] = None

    if payload.session_id is not None:
        session = (
            db.query(InterviewSession)
            .filter(InterviewSession.id == payload.session_id, InterviewSession.candidate_id == current_user.id)
            .first()
        )
        if not session:
            raise HTTPException(status_code=404, detail="目标会话不存在")

    resume_text = (payload.resume_context or "").strip()
    resume_filename = payload.resume_filename
    if not resume_text and payload.resume_id:
        res_row = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
        if res_row:
            resume_text = res_row.extracted_text or res_row.summary or ""
            resume_filename = resume_filename or res_row.filename

    if session is None:
        now = datetime.now(timezone.utc)
        title = _derive_title(payload.job_title, payload.job_description, 1)
        session = InterviewSession(
            candidate_id=current_user.id,
            session_type="ai_text",
            mode="mock",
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
        created_new = True
    else:
        if resume_text:
            session.resume_content = resume_text
        if payload.job_description:
            session.job_description = payload.job_description
        if payload.company_info:
            session.company_info = payload.company_info
        if payload.max_questions:
            session.max_questions = payload.max_questions
        session.status = "active"
        session.question_count = 0
        session.updated_at = datetime.now(timezone.utc)
        if not session.title:
            session.title = _derive_title(session.job_title or "", session.job_description or "", session.round_index or 1)
        # Clear any stale messages when restarting / regenerating opening
        db.query(InterviewMessage).filter(InterviewMessage.session_id == session.id).delete()
        db.commit()
        db.refresh(session)
        graph_mod.reset_session_checkpoint(session.id)

    session_id = session.id
    existing_plan = session.interview_plan if isinstance(session.interview_plan, list) else []
    inputs = {
        "messages": [],
        "resume_context": session.resume_content or "",
        "job_description": session.job_description or session.job_title or "",
        "company_info": session.company_info or "未知",
        "interviewer_personality": session.interviewer_personality or "friendly",
        "mode": "mock",
        "session_id": session_id,
        "interview_plan": existing_plan,
        "current_question_index": 0,
        "max_questions": session.max_questions or 5,
        "question_count": 0,
        "turn_phase": "opening",
        "api_config": api_config,
        "round_index": session.round_index or 1,
        "round_type": session.round_type or "tech_initial",
    }

    try:
        ig = graph_mod.get_interview_graph()
        config = {"configurable": {"thread_id": f"mm-session-{session_id}"}}
        first_question = ""
        async for event in ig.astream_events(inputs, config=config, version="v1"):
            kind = event["event"]
            if kind == "on_chat_model_stream":
                node_name = event.get("metadata", {}).get("langgraph_node", "")
                if node_name == "responder":
                    chunk_text = event["data"]["chunk"].content
                    if chunk_text:
                        first_question += chunk_text
            elif kind == "on_chain_end" and event.get("name") == "responder" and not first_question:
                out = event["data"].get("output")
                if isinstance(out, dict) and out.get("messages"):
                    first_question = getattr(out["messages"][-1], "content", "") or ""

        if not first_question:
            first_question = "你好，我是本轮面试官。请先做一个简短的自我介绍，并重点介绍一个你最有代表性的项目。"

        db.add(
            InterviewMessage(
                session_id=session_id,
                role="assistant",
                content=first_question,
                question_index=0,
            )
        )
        session.updated_at = datetime.now(timezone.utc)
        db.commit()

        log_audit(
            db,
            action="ai_interview_start",
            resource=f"interview_session:{session_id}",
            user_id=current_user.id,
            request=request,
            details={"round_index": session.round_index, "personality": session.interviewer_personality},
        )

        return AIInterviewStartResponse(
            success=True,
            session_id=session_id,
            title=session.title or "",
            max_questions=session.max_questions or 5,
            round_index=session.round_index or 1,
            round_type=session.round_type or "tech_initial",
            first_question=first_question,
        )
    except Exception as e:
        logger.error("[AIInterview] 启动失败: %s", e, exc_info=True)
        if created_new:
            try:
                db.delete(session)
                db.commit()
            except Exception:
                db.rollback()
        raise HTTPException(status_code=500, detail=_friendly_llm_error(e))


@router.post("/stream")
async def stream_ai_chat(
    payload: AIChatStreamRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    """SSE streaming turn for AI text interview with DB state hydration."""
    if not payload.message or not payload.message.strip():
        raise HTTPException(status_code=400, detail="回答内容不能为空")

    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == payload.session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="面试会话不存在")

    api_config = _to_api_config_dict(payload.api_config)
    try:
        llms.resolve_channel_config(api_config, "fast")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    existing_msgs = (
        db.query(InterviewMessage)
        .filter(InterviewMessage.session_id == session.id)
        .order_by(InterviewMessage.id.asc())
        .all()
    )
    last_q_idx = existing_msgs[-1].question_index if existing_msgs else 0
    interview_plan = session.interview_plan if isinstance(session.interview_plan, list) else []

    from langchain_core.messages import HumanMessage

    inputs = {
        "messages": [HumanMessage(content=payload.message.strip())],
        "resume_context": session.resume_content or "",
        "job_description": session.job_description or session.job_title or "",
        "company_info": session.company_info or "未知",
        "interviewer_personality": session.interviewer_personality or "friendly",
        "mode": "mock",
        "session_id": session.id,
        "interview_plan": interview_plan,
        "current_question_index": last_q_idx,
        "question_count": last_q_idx,
        "max_questions": session.max_questions or len(interview_plan) or 5,
        "turn_phase": "feedback",
        "api_config": api_config,
        "round_index": session.round_index or 1,
        "round_type": session.round_type or "tech_initial",
    }

    session_id = session.id
    user_msg_text = payload.message.strip()

    async def event_generator() -> AsyncGenerator[str, None]:
        ai_content = ""
        final_q_idx = last_q_idx
        ai_saved = False

        def _persist_ai_reply() -> None:
            nonlocal ai_saved
            if ai_saved or not ai_content.strip():
                return
            wdb = SessionLocal()
            try:
                wdb.add(
                    InterviewMessage(
                        session_id=session_id,
                        role="assistant",
                        content=ai_content,
                        question_index=final_q_idx,
                    )
                )
                s_row = wdb.query(InterviewSession).filter(InterviewSession.id == session_id).first()
                if s_row:
                    s_row.updated_at = datetime.now(timezone.utc)
                wdb.commit()
                ai_saved = True
            except Exception as save_err:
                logger.error("[AIInterview] 持久化 AI 回复失败: %s", save_err)
                wdb.rollback()
            finally:
                wdb.close()

        try:
            # Persist user message immediately & bump session updated_at
            wdb = SessionLocal()
            try:
                wdb.add(
                    InterviewMessage(
                        session_id=session_id,
                        role="user",
                        content=user_msg_text,
                        question_index=last_q_idx,
                    )
                )
                s_row = wdb.query(InterviewSession).filter(InterviewSession.id == session_id).first()
                if s_row:
                    s_row.updated_at = datetime.now(timezone.utc)
                wdb.commit()
            finally:
                wdb.close()

            ig = graph_mod.get_interview_graph()
            config = {"configurable": {"thread_id": f"mm-session-{session_id}"}}
            emitted_summary_via_stream = False

            async for event in ig.astream_events(inputs, config=config, version="v1"):
                kind = event["event"]
                if kind == "on_chat_model_stream":
                    node_name = event.get("metadata", {}).get("langgraph_node", "")
                    if node_name in ("responder", "summary"):
                        chunk_text = event["data"]["chunk"].content
                        if chunk_text:
                            if node_name == "summary":
                                emitted_summary_via_stream = True
                            ai_content += chunk_text
                            yield f"data: {json.dumps({'type': 'token', 'content': chunk_text}, ensure_ascii=False)}\n\n"
                elif kind == "on_chain_end":
                    output = event["data"].get("output")
                    if isinstance(output, dict):
                        if "current_question_index" in output:
                            final_q_idx = output["current_question_index"]
                        if "question_count" in output and output["question_count"] is not None:
                            q_cnt = int(output["question_count"])
                            max_q = int(output.get("max_questions") or inputs["max_questions"])
                            udb = SessionLocal()
                            try:
                                s_row = udb.query(InterviewSession).filter(InterviewSession.id == session_id).first()
                                if s_row:
                                    s_row.question_count = q_cnt
                                    s_row.updated_at = datetime.now(timezone.utc)
                                    udb.commit()
                            finally:
                                udb.close()

                            yield f"data: {json.dumps({'type': 'state_update', 'content': json.dumps({'question_count': q_cnt, 'max_questions': max_q})}, ensure_ascii=False)}\n\n"
                        # If node_summary returned content without streaming chunks, emit it now
                        if (
                            event.get("name") == "summary"
                            and not emitted_summary_via_stream
                            and output.get("messages")
                        ):
                            msg_obj = output["messages"][-1]
                            summary_txt = getattr(msg_obj, "content", "")
                            if summary_txt:
                                ai_content += summary_txt
                                yield f"data: {json.dumps({'type': 'token', 'content': summary_txt}, ensure_ascii=False)}\n\n"

            _persist_ai_reply()
            yield f"data: {json.dumps({'type': 'done', 'content': '[DONE]'}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error("[AIInterview] SSE 流式错误: %s", e, exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'content': _friendly_llm_error(e)}, ensure_ascii=False)}\n\n"
        finally:
            # Always persist partial/completed AI output even if client disconnects or aborts mid-stream
            _persist_ai_reply()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ============================================================================
# Hint & Rollback
# ============================================================================


@router.get("/hint/{session_id}/{question_index}")
def get_question_hint(
    session_id: int,
    question_index: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    sess = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not sess or not isinstance(sess.interview_plan, list) or not sess.interview_plan:
        raise HTTPException(status_code=404, detail="面试计划不存在")

    idx = max(0, min(question_index, len(sess.interview_plan) - 1))
    q = sess.interview_plan[idx]
    hint = (q.get("hint") or "").strip()
    if not hint:
        return {
            "success": True,
            "generating": True,
            "hint": "AI 正在整理本题回答思路，请稍等几秒再试...",
            "topic": q.get("topic", ""),
            "question": q.get("content", ""),
        }
    return {
        "success": True,
        "generating": False,
        "hint": hint,
        "topic": q.get("topic", ""),
        "question": q.get("content", ""),
    }


@router.post("/rollback")
def rollback_ai_chat(
    payload: AIRollbackRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    sess = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == payload.session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="面试会话不存在")

    msgs = (
        db.query(InterviewMessage)
        .filter(InterviewMessage.session_id == sess.id)
        .order_by(InterviewMessage.id.asc())
        .all()
    )
    if payload.index == 0:
        for m in msgs:
            db.delete(m)
        sess.question_count = 0
        sess.status = "active"
    else:
        if payload.index > len(msgs):
            raise HTTPException(status_code=400, detail="回退索引超出消息数量")
        to_delete = msgs[payload.index :]
        for m in to_delete:
            db.delete(m)
        remaining = msgs[: payload.index]
        user_cnt = sum(1 for m in remaining if m.role == "user")
        sess.question_count = user_cnt
        sess.status = "active"

    sess.updated_at = datetime.now(timezone.utc)
    db.commit()
    graph_mod.reset_session_checkpoint(sess.id)
    return {"success": True, "message": f"会话已回退至第 {payload.index} 条消息"}


# ============================================================================
# Session & Overall 6D Ability Profiles
# ============================================================================


@router.get("/profile/session/{session_id}")
def get_session_profile(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    sess = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.candidate_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="面试会话不存在")

    if not sess.candidate_profile:
        return {"success": False, "message": "能力画像正在后台生成中，请稍后刷新"}

    return {
        "success": True,
        "profile": sess.candidate_profile,
        "has_report": sess.report is not None,
    }


@router.post("/profile/overall/generate")
async def generate_overall_profile(
    payload: Optional[OverallProfileGenerateRequest] = None,
    current_user: UserModel = Depends(get_current_active_user),
):
    try:
        api_config = _to_api_config_dict(payload.api_config) if payload else None
        return await analysis.generate_overall_ability_profile(
            user_id=current_user.id,
            api_config=api_config,
        )
    except ValueError as e:
        return {"success": False, "message": str(e)}
    except Exception as e:
        logger.error("[AIInterview] 生成综合能力画像失败: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=_friendly_llm_error(e))


@router.get("/profile/overall")
def get_overall_profile(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    row = db.query(UserAbilityProfile).filter(UserAbilityProfile.user_id == current_user.id).first()
    if not row or not row.profile_data:
        return {"success": False, "message": "尚未生成综合能力画像，请点击「生成综合画像」按钮。"}
    return {
        "success": True,
        "profile": row.profile_data,
        "generated_at": row.updated_at.isoformat() if row.updated_at else None,
    }
