"""Interview summary, 6D candidate profiling, Report sync, and overall multi-session aggregation."""

import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.core.ai_interview import llms
from src.db.database import SessionLocal
from src.models.business import (
    InterviewAnswer,
    InterviewMessage,
    InterviewSession,
    Report,
    ReportDimension,
    UserAbilityProfile,
)

logger = logging.getLogger(__name__)

_overall_locks: Dict[int, asyncio.Lock] = {}
_last_overall_ts: Dict[int, float] = {}
COOLDOWN_SECONDS = 30

DIMENSION_LABELS = {
    "professional_competence": "专业能力",
    "execution_results": "执行与结果导向",
    "logic_problem_solving": "逻辑与问题解决",
    "communication": "沟通表达力",
    "growth_potential": "成长潜力",
    "collaboration": "协作能力",
}


def build_qa_history(messages: List[Any]) -> List[Dict[str, str]]:
    """Extract (AI question -> User answer) pairs from session messages."""
    qa_history: List[Dict[str, str]] = []
    if not messages:
        return qa_history

    for i in range(len(messages) - 1):
        msg = messages[i]
        nxt = messages[i + 1]
        role = msg.role if hasattr(msg, "role") else msg.get("role", "")
        next_role = nxt.role if hasattr(nxt, "role") else nxt.get("role", "")
        content = msg.content if hasattr(msg, "content") else msg.get("content", "")
        next_content = nxt.content if hasattr(nxt, "content") else nxt.get("content", "")

        if role == "assistant" and next_role == "user":
            if (content or "").strip() and (next_content or "").strip():
                qa_history.append({"question": content.strip(), "answer": next_content.strip()})
    return qa_history


def _default_profile(note: str = "面试数据较少，已生成基础评估。") -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    return {
        "professional_competence": {"score": 6.5, "evidence": note},
        "execution_results": {"score": 6.5, "evidence": note},
        "logic_problem_solving": {"score": 6.5, "evidence": note},
        "communication": {"score": 7.0, "evidence": note},
        "growth_potential": {"score": 7.0, "evidence": note},
        "collaboration": {"score": 6.8, "evidence": note},
        "skill_tags": [],
        "overall_assessment": note,
        "key_strengths": ["完成了本轮模拟面试对话"],
        "key_weaknesses": ["可补充更多量化成果与底层原理细节"],
        "recommendation": "maybe",
        "confidence": 0.65,
        "last_updated": now_iso,
    }


def _extract_json_object(text: str) -> Dict[str, Any]:
    cleaned = (text or "").strip()
    m = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", cleaned)
    if m:
        cleaned = m.group(1)
    return json.loads(cleaned)


def _clamp_score10(val: Any) -> float:
    try:
        num = float(val)
    except (TypeError, ValueError):
        return 6.5
    return round(max(0.0, min(10.0, num)), 1)


def _normalize_profile(raw: Dict[str, Any]) -> Dict[str, Any]:
    base = _default_profile()
    for key in DIMENSION_LABELS:
        item = raw.get(key)
        if isinstance(item, dict):
            base[key] = {
                "score": _clamp_score10(item.get("score", 6.5)),
                "evidence": str(item.get("evidence") or "结合对话表现综合评估"),
                "trend": item.get("trend"),
            }
    base["skill_tags"] = [str(t) for t in (raw.get("skill_tags") or [])][:10]
    base["overall_assessment"] = str(raw.get("overall_assessment") or base["overall_assessment"])
    base["key_strengths"] = [str(s) for s in (raw.get("key_strengths") or base["key_strengths"])][:6]
    base["key_weaknesses"] = [str(w) for w in (raw.get("key_weaknesses") or base["key_weaknesses"])][:6]
    rec = str(raw.get("recommendation") or "maybe").lower()
    base["recommendation"] = rec if rec in ("hire", "maybe", "no_hire") else "maybe"
    try:
        conf = float(raw.get("confidence", 0.75))
    except (TypeError, ValueError):
        conf = 0.75
    base["confidence"] = round(max(0.0, min(1.0, conf)), 2)
    base["last_updated"] = str(raw.get("last_updated") or datetime.now(timezone.utc).isoformat())
    return base


async def generate_interview_summary(
    messages: List[Any],
    api_config: Optional[Dict[str, Any]] = None,
    session_id: Optional[int] = None,
) -> str:
    """Generate concise Markdown feedback summary text via Smart LLM using persisted DB history."""
    try:
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

        system_prompt = """你是资深技术面试官。本轮模拟面试已经全部结束，请根据完整的面试问答记录生成一份简洁专业的 Markdown 格式面试总结报告，必须包含以下四个部分：

### 1. 综合评分
给出 0-100 分的客观评分及一句话总评。

### 2. 主要优点
- 列出 2-3 条具体表现亮点。

### 3. 主要不足
- 列出 2-3 条可改进之处。

### 4. 面试提升建议
- 列出 2-3 条可落地的后续准备建议。

注意：面试已经结束，不要再向候选人提出新的面试问题。"""

        # Prefer full persisted conversation from DB so summary survives restarts & rollbacks
        source_messages = messages
        if session_id is not None:
            db = SessionLocal()
            try:
                db_msgs = (
                    db.query(InterviewMessage)
                    .filter(InterviewMessage.session_id == session_id)
                    .order_by(InterviewMessage.id.asc())
                    .all()
                )
                if db_msgs:
                    source_messages = db_msgs
            finally:
                db.close()

        llm_messages: List[Any] = [SystemMessage(content=system_prompt)]
        for msg in source_messages:
            if hasattr(msg, "role"):
                role = msg.role
            elif hasattr(msg, "type"):
                role = {"human": "user", "ai": "assistant", "system": "system"}.get(msg.type, "")
            elif isinstance(msg, dict):
                role = msg.get("role", "")
            else:
                role = ""

            content = msg.content if hasattr(msg, "content") else (msg.get("content", "") if isinstance(msg, dict) else "")
            if not content:
                continue
            if role == "user":
                llm_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                llm_messages.append(AIMessage(content=content))

        llm_messages.append(
            HumanMessage(content="以上为本轮面试的全部问答记录。现在面试已正式结束，请立即按要求输出最终的 Markdown 格式面试总结报告。")
        )

        smart_llm = llms.get_llm_for_request(api_config, channel="smart", temperature=0.5)
        resp = await smart_llm.ainvoke(llm_messages)
        return resp.content if hasattr(resp, "content") else str(resp)
    except Exception as e:
        logger.error("[Summary] 生成面试总结失败: %s", e, exc_info=True)
        return "本次模拟面试已结束，正在为您整理 6 维能力评估报告，请点击下方「本轮 6 维画像」或「查看完整报告」查看详情。"


def sync_profile_to_report(
    session_id: int,
    profile: Dict[str, Any],
    summary_text: Optional[str] = None,
    qa_history: Optional[List[Dict[str, str]]] = None,
) -> None:
    """Persist candidate_profile on InterviewSession AND sync to MianMianMaster Report/ReportDimension tables."""
    db = SessionLocal()
    try:
        session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
        if not session:
            return

        session.candidate_profile = profile
        session.status = "completed"
        now = datetime.now(timezone.utc)
        if not session.end_time:
            session.end_time = now
        if not session.total_duration_seconds and session.start_time:
            st = session.start_time
            if st.tzinfo is None:
                st = st.replace(tzinfo=timezone.utc)
            session.total_duration_seconds = max(30, int((now - st).total_seconds()))

        # Map 0-10 scores to 0-100 scale
        dim_scores_100 = {
            k: round(_clamp_score10(profile.get(k, {}).get("score", 6.5)) * 10.0, 1)
            for k in DIMENSION_LABELS
        }
        overall_100 = round(sum(dim_scores_100.values()) / len(dim_scores_100), 1)
        technical_score = dim_scores_100["professional_competence"]
        behavioral_score = round((dim_scores_100["execution_results"] + dim_scores_100["collaboration"]) / 2.0, 1)
        communication_score = dim_scores_100["communication"]
        problem_solving_score = dim_scores_100["logic_problem_solving"]

        percentile = int(max(10, min(99, round(overall_100))))
        top_pct = max(1, 100 - percentile)
        ranking = f"TOP {top_pct}%"

        session.score = overall_100
        if summary_text:
            session.feedback = summary_text
        elif not session.feedback:
            session.feedback = profile.get("overall_assessment", "")

        # Populate InterviewAnswer records if empty so /report Q&A review works seamlessly
        if qa_history and not session.answers:
            for qa in qa_history:
                db.add(
                    InterviewAnswer(
                        session_id=session.id,
                        question_text=qa["question"][:2000],
                        answer=qa["answer"][:4000],
                        score=overall_100,
                        feedback=profile.get("overall_assessment", "AI 已结合整场表现综合评估。"),
                        keywords_matched=profile.get("skill_tags", [])[:5],
                        duration_seconds=max(15, (session.total_duration_seconds or 180) // max(1, len(qa_history))),
                    )
                )

        # Upsert Report
        report = db.query(Report).filter(Report.session_id == session.id).first()
        suggestions = [
            f"针对「{w}」结合实际项目复盘补充量化数据与底层原理。"
            for w in (profile.get("key_weaknesses") or [])[:3]
        ] or ["建议开启下一轮深度追问面试，持续打磨高频考点表达。"]

        job_display = (session.job_title or session.title or "AI 模拟面试")[:120]
        if report is None:
            report = Report(
                session_id=session.id,
                user_id=session.candidate_id,
                job_title=job_display,
                mode=session.session_type or session.mode or "ai_text",
                overall_score=overall_100,
                technical_score=technical_score,
                behavioral_score=behavioral_score,
                communication_score=communication_score,
                problem_solving_score=problem_solving_score,
                percentile=percentile,
                ranking=ranking,
                summary=profile.get("overall_assessment") or summary_text or "",
                strengths=profile.get("key_strengths") or [],
                weaknesses=profile.get("key_weaknesses") or [],
                suggestions=suggestions,
            )
            db.add(report)
            db.flush()
        else:
            report.overall_score = overall_100
            report.technical_score = technical_score
            report.behavioral_score = behavioral_score
            report.communication_score = communication_score
            report.problem_solving_score = problem_solving_score
            report.percentile = percentile
            report.ranking = ranking
            report.summary = profile.get("overall_assessment") or summary_text or report.summary
            report.strengths = profile.get("key_strengths") or report.strengths
            report.weaknesses = profile.get("key_weaknesses") or report.weaknesses
            report.suggestions = suggestions
            db.query(ReportDimension).filter(ReportDimension.report_id == report.id).delete()

        for key, label in DIMENSION_LABELS.items():
            evidence = str(profile.get(key, {}).get("evidence") or "")
            db.add(
                ReportDimension(
                    report_id=report.id,
                    name=label,
                    score=dim_scores_100[key],
                    comment=evidence,
                )
            )

        db.commit()
        logger.info("[Analysis] 会话 %s 画像与多维报告已同步落库 (score=%.1f)", session_id, overall_100)
    except Exception as e:
        logger.error("[Analysis] 同步画像至报告表失败: %s", e, exc_info=True)
        db.rollback()
    finally:
        db.close()


async def trigger_background_analysis(
    session_id: int,
    api_config: Optional[Dict[str, Any]] = None,
    summary_text: Optional[str] = None,
) -> Dict[str, Any]:
    """Run 6D candidate analysis asynchronously and sync results to DB & Report."""
    db = SessionLocal()
    try:
        session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
        if not session:
            return _default_profile()
        resume = session.resume_content or ""
        job_desc = session.job_description or session.job_title or ""
        company_info = session.company_info or session.company or "未知"
        messages = (
            db.query(InterviewMessage)
            .filter(InterviewMessage.session_id == session_id)
            .order_by(InterviewMessage.id.asc())
            .all()
        )
        qa_history = build_qa_history(messages)
    finally:
        db.close()

    if not qa_history:
        profile = _default_profile("暂无有效问答记录。")
        sync_profile_to_report(session_id, profile, summary_text=summary_text, qa_history=[])
        return profile

    qa_text = "\n\n".join(f"Q{i + 1}: {qa['question']}\nA{i + 1}: {qa['answer']}" for i, qa in enumerate(qa_history))
    prompt = f"""你是一位资深技术面试官和人才评估专家。请对候选人进行全面、客观的 6 维度能力分析。

【简历信息】：
{resume[:4000]}

【岗位要求】：
{job_desc[:2000]}

【公司背景】：
{company_info}

【面试问答记录】（共 {len(qa_history)} 轮）：
{qa_text[:6000]}

请从以下 6 个维度打分（0-10分，支持小数）并给出支撑证据：
1. professional_competence（专业能力）
2. execution_results（执行与结果导向）
3. logic_problem_solving（逻辑与问题解决）
4. communication（沟通表达力）
5. growth_potential（成长潜力）
6. collaboration（协作能力）

提取 5-10 个技能标签 skill_tags，给出 overall_assessment、key_strengths、key_weaknesses、recommendation（hire/maybe/no_hire）、confidence（0-1）。

请直接输出纯 JSON，不要包含 markdown 代码块或额外说明：
{{
  "professional_competence": {{"score": 7.5, "evidence": "..."}},
  "execution_results": {{"score": 8.0, "evidence": "..."}},
  "logic_problem_solving": {{"score": 7.0, "evidence": "..."}},
  "communication": {{"score": 7.5, "evidence": "..."}},
  "growth_potential": {{"score": 8.0, "evidence": "..."}},
  "collaboration": {{"score": 7.5, "evidence": "..."}},
  "skill_tags": ["Vue3", "TypeScript"],
  "overall_assessment": "...",
  "key_strengths": ["...", "..."],
  "key_weaknesses": ["...", "..."],
  "recommendation": "maybe",
  "confidence": 0.78,
  "last_updated": "{datetime.now(timezone.utc).isoformat()}"
}}"""

    try:
        smart_llm = llms.get_llm_for_request(api_config, channel="smart", temperature=0.3)
        resp = await smart_llm.ainvoke(prompt)
        raw_text = resp.content if hasattr(resp, "content") else str(resp)
        profile = _normalize_profile(_extract_json_object(raw_text))
    except Exception as e:
        logger.error("[Analysis] LLM 画像生成失败，使用兜底画像: %s", e)
        profile = _default_profile("AI 画像模型调用异常，已生成基础评估，您可稍后重试。")

    sync_profile_to_report(session_id, profile, summary_text=summary_text, qa_history=qa_history)
    return profile


async def process_interview_summary(
    session_id: int,
    messages: List[Any],
    api_config: Optional[Dict[str, Any]] = None,
    trigger_analysis: bool = True,
) -> str:
    """Unified completion flow: generate summary text -> mark completed -> trigger async 6D analysis."""
    summary = await generate_interview_summary(messages, api_config=api_config, session_id=session_id)

    db = SessionLocal()
    try:
        sess = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
        if sess:
            now = datetime.now(timezone.utc)
            sess.status = "completed"
            sess.feedback = summary
            sess.end_time = now
            sess.updated_at = now
            db.commit()
    finally:
        db.close()

    if trigger_analysis:
        asyncio.create_task(trigger_background_analysis(session_id, api_config=api_config, summary_text=summary))

    return summary


async def generate_overall_ability_profile(
    user_id: int,
    api_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Aggregate up to 5 latest interview series final profiles with time decay weights."""
    lock = _overall_locks.setdefault(user_id, asyncio.Lock())
    if lock.locked():
        raise ValueError("综合画像正在生成中，请稍候...")

    async with lock:
        now_ts = datetime.now(timezone.utc).timestamp()
        last_ts = _last_overall_ts.get(user_id, 0.0)
        if now_ts - last_ts < COOLDOWN_SECONDS:
            rem = int(COOLDOWN_SECONDS - (now_ts - last_ts))
            raise ValueError(f"生成过于频繁，请等待 {rem} 秒后再试")

        db = SessionLocal()
        try:
            sessions = (
                db.query(InterviewSession)
                .filter(
                    InterviewSession.candidate_id == user_id,
                    InterviewSession.candidate_profile.isnot(None),
                )
                .order_by(InterviewSession.updated_at.desc(), InterviewSession.id.desc())
                .limit(30)
                .all()
            )
            # Deduplicate by series_id (keep latest round per series)
            seen_series = set()
            recent_profiles: List[Dict[str, Any]] = []
            for s in sessions:
                key = s.series_id or f"single-{s.id}"
                if key in seen_series:
                    continue
                seen_series.add(key)
                if isinstance(s.candidate_profile, dict):
                    recent_profiles.append(s.candidate_profile)
                if len(recent_profiles) >= 5:
                    break
        finally:
            db.close()

        if not recent_profiles:
            return {
                "success": False,
                "message": "暂无已完成且含画像的 AI 面试记录，请先完成至少一场模拟面试。",
            }

        weighted = [
            {"index": i + 1, "weight": round(max(0.4, 1.0 - i * 0.15), 2), "profile": p}
            for i, p in enumerate(recent_profiles)
        ]

        warning: Optional[str] = None
        if len(recent_profiles) < 3:
            warning = f"当前仅基于 {len(recent_profiles)} 次面试系列生成，完成更多面试后评估将更准确。"

        try:
            smart_llm = llms.get_llm_for_request(api_config, channel="smart", temperature=0.3)
            prompt = f"""你是一位资深人才评估专家。请根据候选人最近 {len(recent_profiles)} 个面试系列的评估记录（最新在前，weight 越高权重越大），生成一份时间加权的综合能力画像。

【历史记录】：
{json.dumps(weighted, ensure_ascii=False, indent=2)[:7000]}

请严格输出纯 JSON（包含 6 维 professional_competence / execution_results / logic_problem_solving / communication / growth_potential / collaboration，每维含 score(0-10) 和 evidence，以及 skill_tags, overall_assessment, key_strengths, key_weaknesses, recommendation, confidence, last_updated）："""
            resp = await smart_llm.ainvoke(prompt)
            raw_text = resp.content if hasattr(resp, "content") else str(resp)
            profile = _normalize_profile(_extract_json_object(raw_text))
        except Exception as e:
            logger.warning("[Ability] LLM 聚合失败，使用数学加权降级: %s", e)
            profile = _math_weighted_fallback(weighted)
            warning = "LLM 聚合暂不可用，已为您采用时间加权算法自动汇总。"

        # Persist into UserAbilityProfile
        db = SessionLocal()
        try:
            existing = db.query(UserAbilityProfile).filter(UserAbilityProfile.user_id == user_id).first()
            if existing:
                existing.profile_data = profile
                existing.updated_at = datetime.now(timezone.utc)
            else:
                db.add(UserAbilityProfile(user_id=user_id, profile_data=profile))
            db.commit()
        finally:
            db.close()

        _last_overall_ts[user_id] = now_ts
        res: Dict[str, Any] = {"success": True, "message": "综合能力画像已生成", "profile": profile}
        if warning:
            res["warning"] = warning
        return res


def _math_weighted_fallback(weighted: List[Dict[str, Any]]) -> Dict[str, Any]:
    total_w = sum(item["weight"] for item in weighted) or 1.0
    latest = weighted[0]["profile"]
    out = _default_profile(latest.get("overall_assessment", "基于历史面试记录加权汇总。"))
    for key in DIMENSION_LABELS:
        score = sum(
            _clamp_score10(item["profile"].get(key, {}).get("score", 6.5)) * item["weight"]
            for item in weighted
        ) / total_w
        out[key] = {
            "score": round(score, 1),
            "evidence": latest.get(key, {}).get("evidence", "基于多次面试加权评估"),
        }
    tags: List[str] = []
    for item in weighted:
        for t in item["profile"].get("skill_tags", []):
            if t not in tags:
                tags.append(t)
    out["skill_tags"] = tags[:10]
    out["key_strengths"] = latest.get("key_strengths", out["key_strengths"])
    out["key_weaknesses"] = latest.get("key_weaknesses", out["key_weaknesses"])
    out["recommendation"] = latest.get("recommendation", "maybe")
    out["confidence"] = latest.get("confidence", 0.75)
    return out
