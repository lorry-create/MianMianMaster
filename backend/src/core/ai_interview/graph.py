"""LangGraph interview workflow: StateGraph(planner -> responder -> summary) with state hydration."""

import logging
import operator
from typing import Annotated, Any, Dict, List, Literal, Optional, TypedDict

from src.core.ai_interview import llms, planner
from src.core.ai_interview.analysis import process_interview_summary
from src.db.database import SessionLocal
from src.models.business import InterviewSession

logger = logging.getLogger(__name__)

_memory_saver = None
_compiled_graph = None

PERSONALITY_PROMPTS = {
    "pressure": "你是一位严格的技术面试官，提问直接且具有挑战性，注重技术深度、边界条件与细节追问，语气专业干练。",
    "friendly": "你是一位温和友好的技术面试官，提问自然且具有鼓励性，注重候选人的整体表现、思路清晰度与沟通能力。",
    "guidance": "你是一位引导型的技术面试官，善于循循善诱，注重候选人分析与解决问题的思维方法，并在必要时给予轻量启发。",
}


class InterviewState(TypedDict):
    messages: Annotated[List[Any], operator.add]
    resume_context: str
    job_description: str
    company_info: str
    mode: str
    session_id: int
    interviewer_personality: Literal["pressure", "friendly", "guidance"]
    interview_plan: List[Dict[str, Any]]
    current_question_index: int
    max_questions: int
    question_count: int
    turn_phase: Literal["opening", "feedback"]
    api_config: Optional[Dict[str, Any]]
    round_index: int
    round_type: str


async def node_planner(state: InterviewState) -> Dict[str, Any]:
    session_id = state["session_id"]
    round_index = state.get("round_index", 1)
    round_type = state.get("round_type", "tech_initial")
    previous_profile = None
    previous_questions: List[str] = []

    db = SessionLocal()
    try:
        sess = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
        if sess:
            round_index = sess.round_index or 1
            round_type = sess.round_type or "tech_initial"
            if round_index > 1 and sess.parent_session_id:
                parent = db.query(InterviewSession).filter(InterviewSession.id == sess.parent_session_id).first()
                if parent:
                    previous_profile = parent.candidate_profile
                    if isinstance(parent.interview_plan, list):
                        previous_questions = [
                            q.get("content", q.get("topic", "")) for q in parent.interview_plan if isinstance(q, dict)
                        ]
    finally:
        db.close()

    interview_plan = await planner.generate_interview_plan(
        resume=state.get("resume_context", ""),
        job_description=state.get("job_description", ""),
        company_info=state.get("company_info", ""),
        max_questions=state.get("max_questions", 5),
        api_config=state.get("api_config"),
        round_type=round_type,
        round_index=round_index,
        previous_profile=previous_profile,
        previous_questions=previous_questions,
        session_id=session_id,
        save_to_db=True,
        generate_hints=True,
    )

    return {
        "interview_plan": interview_plan,
        "current_question_index": 0,
        "question_count": 0,
        "turn_phase": "opening",
        "round_index": round_index,
        "round_type": round_type,
    }


async def node_responder(state: InterviewState) -> Dict[str, Any]:
    from langchain_core.messages import HumanMessage

    idx = state.get("current_question_index", 0)
    plan = state.get("interview_plan", [])
    messages = state.get("messages", [])
    turn_phase = state.get("turn_phase", "opening")
    personality = state.get("interviewer_personality", "friendly")
    personality_prompt = PERSONALITY_PROMPTS.get(personality, PERSONALITY_PROMPTS["friendly"])

    fast_llm = llms.get_llm_for_request(state.get("api_config"), channel="fast")

    # 1. Opening phase
    if turn_phase == "opening":
        first_q = plan[idx]["content"] if idx < len(plan) else "请做一个简短的自我介绍。"
        round_index = state.get("round_index", 1)
        round_type = state.get("round_type", "tech_initial")
        focus = planner.ROUND_STRATEGIES.get(round_type, planner.ROUND_STRATEGIES["tech_initial"])["focus"]

        prompt = f"""{personality_prompt}
今天是第 {round_index} 轮面试（侧重点：{focus}）。
请先简洁地向候选人问好（说明你是本轮面试官以及本轮考察侧重点），然后自然地提出以下第一个问题：

问题：{first_q}

请直接输出你的发言，不要包含多余前缀。"""
        response = await fast_llm.ainvoke([HumanMessage(content=prompt)])
        return {
            "messages": [response],
            "turn_phase": "feedback",
        }

    # 2. Feedback phase
    user_response = messages[-1].content if messages else ""
    next_idx = idx + 1

    if next_idx >= len(plan):
        return {
            "current_question_index": next_idx,
            "question_count": state.get("question_count", 0) + 1,
        }

    current_q = plan[idx]["content"] if idx < len(plan) else ""
    next_q = plan[next_idx]["content"]

    prompt = f"""{personality_prompt}

候选人刚刚回答了以下问题：
问题：{current_q}
回答：{user_response}

请生成一句简短自然的过渡评价（1-2句话，切中要点但不要展开长篇点评），然后自然引出下一道题目。

下一道题目：{next_q}

请直接输出你的回复（不要输出"回复："等前缀）。"""
    response = await fast_llm.ainvoke([HumanMessage(content=prompt)])

    return {
        "messages": [response],
        "current_question_index": next_idx,
        "question_count": state.get("question_count", 0) + 1,
        "max_questions": state.get("max_questions", len(plan)),
    }


async def node_summary(state: InterviewState) -> Dict[str, Any]:
    from langchain_core.messages import AIMessage

    summary = await process_interview_summary(
        session_id=state["session_id"],
        messages=state.get("messages", []),
        api_config=state.get("api_config"),
        trigger_analysis=True,
    )
    return {
        "messages": [AIMessage(content=summary)],
        "question_count": state.get("question_count"),
        "max_questions": state.get("max_questions"),
    }


def _route_entry(state: InterviewState) -> str:
    return "planner" if not state.get("interview_plan") else "responder"


def _route_after_responder(state: InterviewState) -> str:
    idx = state.get("current_question_index", 0)
    plan = state.get("interview_plan", [])
    return "summary" if idx >= len(plan) else "__end__"


def reset_session_checkpoint(session_id: int) -> None:
    """Clear in-memory LangGraph checkpoint state for a session (used on rollback or opening regeneration)."""
    global _memory_saver
    if _memory_saver is None:
        return
    thread_id = f"mm-session-{session_id}"
    try:
        storage = getattr(_memory_saver, "storage", None)
        if isinstance(storage, dict) and thread_id in storage:
            del storage[thread_id]
        writes = getattr(_memory_saver, "writes", None)
        if isinstance(writes, dict):
            stale_keys = [k for k in writes.keys() if (isinstance(k, tuple) and k and k[0] == thread_id) or k == thread_id]
            for k in stale_keys:
                del writes[k]
        logger.info("[Graph] 已清理会话 %s 的 LangGraph 内存检查点", session_id)
    except Exception as e:
        logger.warning("[Graph] 清理检查点时出现非致命异常: %s", e)


def get_interview_graph():
    global _compiled_graph, _memory_saver
    if _compiled_graph is None:
        from langgraph.checkpoint.memory import MemorySaver
        from langgraph.graph import END, StateGraph

        if _memory_saver is None:
            _memory_saver = MemorySaver()
        workflow = StateGraph(InterviewState)
        workflow.add_node("planner", node_planner)
        workflow.add_node("responder", node_responder)
        workflow.add_node("summary", node_summary)

        workflow.set_conditional_entry_point(
            _route_entry,
            {"planner": "planner", "responder": "responder"},
        )
        workflow.add_edge("planner", "responder")
        workflow.add_conditional_edges(
            "responder",
            _route_after_responder,
            {"__end__": END, "summary": "summary"},
        )
        workflow.add_edge("summary", END)
        _compiled_graph = workflow.compile(checkpointer=_memory_saver)
    return _compiled_graph
