"""Streaming voice interview engine using OpenAI-compatible Omni multimodal models."""

import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Dict, List, Optional

from src.core.ai_interview import analysis, llms, planner
from src.db.database import SessionLocal
from src.models.business import InterviewMessage, InterviewSession

logger = logging.getLogger(__name__)


def _save_message_sync(
    session_id: int,
    role: str,
    content: str,
    question_index: int = 0,
    audio_url: Optional[str] = None,
) -> None:
    if not content and not audio_url:
        return
    db = SessionLocal()
    try:
        db.add(
            InterviewMessage(
                session_id=session_id,
                role=role,
                content=content or "",
                question_index=question_index,
                audio_url=audio_url,
            )
        )
        sess = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
        if sess:
            sess.updated_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as e:
        logger.error("[Voice] 保存消息失败: %s", e)
        db.rollback()
    finally:
        db.close()


def calculate_interview_progress(
    history: List[Dict[str, Any]],
    plan: List[Dict[str, Any]],
    initial_q_idx: int = 0,
) -> Dict[str, Any]:
    """Infer current question index, follow-up count, and completion from voice transcript history."""
    current_q_idx = initial_q_idx
    follow_up_count = 0
    last_q_text = ""
    last_planned_q_found = False

    if not plan:
        return {"current_q_idx": 0, "follow_up_count": 0, "last_q_text": "", "is_complete": False}

    chinese_nums = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]

    def is_match(ai_content: str, q_topic: str, q_content: str, q_idx: int) -> bool:
        clean_ai = re.sub(r"[^\w\u4e00-\u9fa5]", "", ai_content)
        num_patterns = [f"第{q_idx + 1}[个题问话]", f"第{q_idx + 1}阶段", f"({q_idx + 1}[.、])"]
        if q_idx < len(chinese_nums):
            num_patterns.append(f"第{chinese_nums[q_idx]}[个题问话]")
        if q_idx == len(plan) - 1:
            num_patterns.extend(["最后一题", "最后一个问题", "结束面试"])
        if any(re.search(p, ai_content) for p in num_patterns):
            return True

        if q_topic:
            clean_topic = re.sub(r"[^\w\u4e00-\u9fa5]", "", q_topic)
            if len(clean_topic) >= 3 and clean_topic in clean_ai:
                return True

        core_text = re.sub(r"[^\w\u4e00-\u9fa5]", "", q_content[:40])
        if len(core_text) >= 12:
            for j in range(len(core_text) - 9):
                if core_text[j : j + 10] in clean_ai:
                    return True
        elif len(core_text) > 4 and core_text in clean_ai:
            return True
        return False

    for msg in history:
        if msg.get("role") != "assistant":
            continue
        content = (msg.get("content") or "").strip()
        if not content:
            continue

        found_next = False
        for i in range(current_q_idx + 1, len(plan)):
            p = plan[i]
            if is_match(content, p.get("topic", ""), p.get("content", ""), i):
                current_q_idx = i
                follow_up_count = 0
                last_q_text = p.get("content", "")
                last_planned_q_found = True
                found_next = True
                break

        if not found_next:
            curr_p = plan[min(current_q_idx, len(plan) - 1)]
            if is_match(content, curr_p.get("topic", ""), curr_p.get("content", ""), current_q_idx):
                if not last_planned_q_found:
                    last_planned_q_found = True
                    last_q_text = curr_p.get("content", "")
                else:
                    follow_up_count += 1
                    last_q_text = content
            elif last_planned_q_found and len(content) > 10:
                follow_up_count += 1
                last_q_text = content

    is_complete = False
    last_ai = ""
    for msg in reversed(history):
        if msg.get("role") == "assistant":
            last_ai = (msg.get("content") or "").lower()
            break
    if current_q_idx >= len(plan) - 1:
        closing = ["面试结束", "再见", "谢谢你的参加", "今天的面试就到这里", "辛苦了", "拜拜", "期待你的加入"]
        if any(kw in last_ai for kw in closing) or follow_up_count >= 3:
            is_complete = True

    return {
        "current_q_idx": current_q_idx,
        "follow_up_count": follow_up_count,
        "last_q_text": last_q_text,
        "is_complete": is_complete,
    }


def build_voice_system_prompt(
    interview_plan: List[Dict[str, Any]],
    current_q_idx: int = 0,
    follow_up_count: int = 0,
    personality: str = "friendly",
) -> str:
    questions_text = "\n".join(
        f"{i + 1}. [{q.get('topic', '')}] {q.get('content', '')}" for i, q in enumerate(interview_plan)
    )
    current_q = interview_plan[current_q_idx].get("content") if current_q_idx < len(interview_plan) else "面试结束"
    next_q = interview_plan[current_q_idx + 1].get("content") if current_q_idx + 1 < len(interview_plan) else "面试结束"
    max_follow = 2
    is_last = current_q_idx >= len(interview_plan) - 1

    tone_map = {
        "pressure": "你是一位严谨犀利的技术面试官，言简意赅，注重考察底层细节。",
        "friendly": "你是一位温和鼓励型的技术面试官，口语自然亲和。",
        "guidance": "你是一位善于启发引导的技术面试官，通过提问帮候选人理清思路。",
    }
    tone = tone_map.get(personality, tone_map["friendly"])

    if follow_up_count >= max_follow:
        if is_last:
            advice = "【面试结项】：已完成全部考察，请做简短一句话评价并友好告别，必须包含「面试结束」。"
        else:
            advice = f"【强制切题】：当前题追问已达上限，请立即切换到第 {current_q_idx + 2} 题并清晰念出题目：{next_q}"
    elif is_last:
        advice = "【最后一题】：如果回答已涵盖核心要点，直接友好结束面试（必须包含「面试结束」）；否则最多追问1次。"
    elif follow_up_count > 0:
        advice = "【当前进度】：已追问过，请不要再追问，评价后直接进入下一题。"
    else:
        advice = f"【当前进度】：第 {current_q_idx + 1} 题首次作答，回答到位则直接进入下一题，仅在过于简略时追问1次。"

    return f"""{tone}
你正在通过语音与候选人进行一对一模拟面试。

【面试计划】：
{questions_text}

【当前状态】：
- 当前步骤：第 {current_q_idx + 1} 题 —— "{current_q}"
- 已追问次数：{follow_up_count} / {max_follow}
- 下一题："{next_q}"

{advice}

【语音对话规范】：
1. 全程口语化中文，禁止使用 Markdown 符号（#, *, -, >）或括号注释。
2. 严禁输出任何面试流程元语言（如"我将判断是否追问"）。
3. 切题时清晰说出"下一题"或"第 X 个问题"。"""


def get_opening_message(first_question: Optional[str] = None, round_index: int = 1) -> str:
    if round_index == 1:
        greeting = "你好，我是你的 AI 语音面试官。"
    elif round_index == 2:
        greeting = "欢迎来到第二轮深度技术面试，我是本轮面试官。"
    else:
        greeting = f"欢迎来到第 {round_index} 轮综合面试，我将继续担任你的面试官。"

    return f"{greeting}\n\n{first_question}" if first_question else f"{greeting}请先做一个简短的自我介绍。"


async def stream_voice_greeting(
    session_id: int,
    greeting_text: str,
    api_config: Optional[Dict[str, Any]] = None,
) -> AsyncGenerator[str, None]:
    """Stream TTS audio + text for opening greeting via Omni model."""
    try:
        client, model_name = llms.get_async_omni_client(api_config)
        completion = await client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": "你是一个语音合成系统。请原封不动地朗读用户提供的文字，不要增删改内容，也不要展开对话。",
                },
                {"role": "user", "content": f"请朗读以下内容：\n\n{greeting_text}"},
            ],
            modalities=["text", "audio"],
            audio={"voice": "Cherry", "format": "wav"},
            stream=True,
        )

        full_text = ""
        async for chunk in completion:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if getattr(delta, "content", None):
                full_text += delta.content
                yield f"data: {json.dumps({'type': 'text', 'content': delta.content}, ensure_ascii=False)}\n\n"
            audio_obj = getattr(delta, "audio", None)
            if audio_obj:
                audio_data = audio_obj.get("data") if isinstance(audio_obj, dict) else getattr(audio_obj, "data", None)
                if audio_data:
                    yield f"data: {json.dumps({'type': 'audio', 'content': audio_data}, ensure_ascii=False)}\n\n"

        final_text = full_text or greeting_text
        yield f"data: {json.dumps({'type': 'done', 'text': final_text}, ensure_ascii=False)}\n\n"
        _save_message_sync(session_id, "assistant", final_text, question_index=0)
    except Exception as e:
        logger.error("[Voice] 开场白流式生成失败: %s", e, exc_info=True)
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"


async def stream_voice_chat(
    session_id: int,
    history: List[Dict[str, Any]],
    audio_base64: Optional[str],
    text_message: Optional[str],
    api_config: Optional[Dict[str, Any]] = None,
    audio_id: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """Process user speech/text and stream Omni text + 24kHz PCM audio chunks."""
    try:
        db = SessionLocal()
        try:
            sess = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
            interview_plan = (sess.interview_plan if sess and isinstance(sess.interview_plan, list) else []) or []
            initial_q_idx = (sess.question_count if sess and isinstance(sess.question_count, int) else 0) or 0
            personality = (sess.interviewer_personality if sess else "friendly") or "friendly"
        finally:
            db.close()

        progress = calculate_interview_progress(history, interview_plan, initial_q_idx)
        current_q_idx = progress["current_q_idx"]
        follow_up_count = progress["follow_up_count"]

        user_content = text_message or "[语音回答]"
        _save_message_sync(session_id, "user", user_content, question_index=current_q_idx, audio_url=audio_id)

        system_prompt = build_voice_system_prompt(
            interview_plan=interview_plan,
            current_q_idx=current_q_idx,
            follow_up_count=follow_up_count,
            personality=personality,
        )

        client, model_name = llms.get_async_omni_client(api_config)
        messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for msg in history[-14:]:
            if msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": msg["content"]})

        if audio_base64:
            messages.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_audio",
                            "input_audio": {"data": f"data:audio/wav;base64,{audio_base64}", "format": "wav"},
                        }
                    ],
                }
            )
        elif text_message:
            messages.append({"role": "user", "content": text_message})

        completion = await client.chat.completions.create(
            model=model_name,
            messages=messages,
            modalities=["text", "audio"],
            audio={"voice": "Cherry", "format": "wav"},
            stream=True,
        )

        full_text = ""
        async for chunk in completion:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if getattr(delta, "content", None):
                full_text += delta.content
                yield f"data: {json.dumps({'type': 'text', 'content': delta.content}, ensure_ascii=False)}\n\n"
            audio_obj = getattr(delta, "audio", None)
            if audio_obj:
                audio_data = audio_obj.get("data") if isinstance(audio_obj, dict) else getattr(audio_obj, "data", None)
                if audio_data:
                    yield f"data: {json.dumps({'type': 'audio', 'content': audio_data}, ensure_ascii=False)}\n\n"

        new_history = history + [
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": full_text},
        ]
        new_progress = calculate_interview_progress(new_history, interview_plan, initial_q_idx=current_q_idx)
        new_q_idx = new_progress["current_q_idx"]
        is_complete = new_progress["is_complete"]

        yield f"data: {json.dumps({'type': 'progress', 'current': new_q_idx + 1}, ensure_ascii=False)}\n\n"

        db = SessionLocal()
        try:
            sess = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
            if sess:
                sess.question_count = new_q_idx
                if is_complete:
                    sess.status = "completed"
                    sess.end_time = datetime.now(timezone.utc)
                db.commit()
        finally:
            db.close()

        _save_message_sync(session_id, "assistant", full_text, question_index=new_q_idx)

        if is_complete:
            yield f"data: {json.dumps({'type': 'complete'}, ensure_ascii=False)}\n\n"

        yield f"data: {json.dumps({'type': 'done', 'text': full_text}, ensure_ascii=False)}\n\n"
    except Exception as e:
        logger.error("[Voice] 语音对话失败: %s", e, exc_info=True)
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"


async def stream_voice_summary(
    session_id: int,
    api_config: Optional[Dict[str, Any]] = None,
) -> AsyncGenerator[str, None]:
    """Generate voice interview summary as SSE stream and trigger 6D background profile."""
    try:
        db = SessionLocal()
        try:
            msgs = (
                db.query(InterviewMessage)
                .filter(InterviewMessage.session_id == session_id)
                .order_by(InterviewMessage.id.asc())
                .all()
            )
            history = [{"role": m.role, "content": m.content} for m in msgs if m.role != "system" and m.content]
        finally:
            db.close()

        summary = await analysis.process_interview_summary(
            session_id=session_id,
            messages=history,
            api_config=api_config,
            trigger_analysis=True,
        )

        for i in range(0, len(summary), 24):
            chunk = summary[i : i + 24]
            yield f"data: {json.dumps({'type': 'summary_text', 'content': chunk}, ensure_ascii=False)}\n\n"

        yield f"data: {json.dumps({'type': 'summary_done', 'text': summary}, ensure_ascii=False)}\n\n"
        _save_message_sync(session_id, "assistant", f"【面试总结】\n\n{summary}")
    except Exception as e:
        logger.error("[Voice] 语音面试总结失败: %s", e, exc_info=True)
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
