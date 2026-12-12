"""Interview Planner module: generates customized question plans & async answer hints."""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

from src.core.ai_interview import llms
from src.db.database import SessionLocal
from src.models.business import InterviewSession

logger = logging.getLogger(__name__)

ROUND_STRATEGIES: Dict[str, Dict[str, str]] = {
    "tech_initial": {
        "focus": "基础专业能力和项目/工作经验",
        "requirements": """
    1. 第 1 道为自我介绍题。
    2. 重点考察简历中提到的核心技能和专业知识。
    3. 至少包含 1 道行为面试题（如：团队合作、解决冲突的经历）。
    4. 题目难度适中，覆盖广度而非深度。
    5. 每道题应该是独立的、具体的问题，不要一道题包含过多子问题。""",
    },
    "tech_deep": {
        "focus": "针对简历项目/经历的深入追问",
        "requirements": """
    1. 不需要自我介绍，直接进入专业问题。
    2. 【重要】基于简历中的具体项目或工作经历进行深挖，而不是出全新的宏大开放题。
    3. 从简历已有内容延伸，逐步深入到专业原理和细节层面。
    4. 可以包含 1 道中等规模的案例分析或方案设计题。
    5. 每道题聚焦单一知识点或能力维度，避免一道题问太多内容。""",
    },
    "hr_comprehensive": {
        "focus": "综合素质、全局思维和软技能",
        "requirements": """
    1. 可以包含 1 道综合性案例题（考察全局分析和方案设计能力）。
    2. 至少包含 2 道行为面试题（考察领导力、抗压能力、职业规划等）。
    3. 考察候选人的沟通表达、价值观和文化匹配度。
    4. 可以出开放性问题，考察候选人的思维广度和深度。""",
    },
    "voice_default": {
        "focus": "全面考察候选人能力",
        "requirements": """
    1. 自我介绍/职业规划
    2. 技术深度（针对简历中的项目经验）
    3. 问题解决能力
    4. 团队协作与沟通
    5. 岗位匹配度""",
    },
}

DEFAULT_QUESTIONS: List[Dict[str, Any]] = [
    {"id": 1, "topic": "自我介绍", "content": "请做一个简短的自我介绍，包括你的教育背景、核心技能和项目经历。", "type": "intro"},
    {"id": 2, "topic": "项目经验", "content": "请介绍一个你最有成就感的项目，你在其中负责了哪些核心模块？", "type": "tech"},
    {"id": 3, "topic": "技术深度", "content": "在你最擅长的技术栈中，有没有遇到过棘手的性能或架构瓶颈？你是如何定位和解决的？", "type": "tech"},
    {"id": 4, "topic": "团队协作", "content": "当你在项目中与同事或产品经理出现方案分歧时，你是如何沟通并推进落地的？", "type": "behavior"},
    {"id": 5, "topic": "职业规划", "content": "结合你应聘的目标岗位，谈谈你未来 1-3 年的技术成长和职业规划。", "type": "behavior"},
]


def _strip_json_fences(text: str) -> str:
    cleaned = (text or "").strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    return cleaned.strip()


def build_planner_prompt(
    resume: str,
    job_description: str,
    company_info: str,
    max_questions: int,
    round_type: str = "tech_initial",
    round_index: int = 1,
    previous_profile: Optional[Dict[str, Any]] = None,
    previous_questions: Optional[List[str]] = None,
) -> str:
    strategy = ROUND_STRATEGIES.get(round_type, ROUND_STRATEGIES["tech_initial"])
    requirements = strategy["requirements"]

    if round_type == "tech_deep" and previous_profile:
        assessment = str(previous_profile.get("overall_assessment", ""))[:200]
        if assessment:
            requirements = requirements.replace(
                "从简历已有内容延伸",
                f"从简历已有内容延伸。上一轮评估供参考：{assessment}",
            )

    company_section = f"\n    【公司信息】：\n    {company_info}\n" if company_info else ""
    prev_q_section = ""
    if previous_questions:
        q_lines = "\n".join(f"    - {q}" for q in previous_questions)
        prev_q_section = f"\n    【上一轮已问过的问题（请勿重复）】：\n{q_lines}\n"

    return f"""你是一位资深面试官。这是第 {round_index} 轮面试（类型：{round_type}）。
你的任务是：根据以下信息，设计**不多不少，正好 {max_questions} 道**面试题目。

【岗位描述】：
{job_description or "未提供"}
{company_section}
【候选人简历】：
{(resume or "未提供")[:6000]}
{prev_q_section}
【本轮面试侧重点】：{strategy["focus"]}

要求：
{requirements}
【重要】：你只能生成 {max_questions} 道题目。

【问题内容规范】：
1. 每个问题必须是直接的、具体的问题，不要包含元语言
2. 保持问题的自然性和专业性，就像真实面试官会问的问题

请严格按照以下 JSON 结构输出，不要包含 markdown 代码块，不要使用 emoji：
{{
  "questions": [
    {{
      "id": 1,
      "topic": "考察主题",
      "content": "具体问题内容",
      "type": "intro/tech/behavior/system_design"
    }}
  ]
}}"""


def parse_plan_response(response_text: str) -> List[Dict[str, Any]]:
    cleaned = _strip_json_fences(response_text)
    plan_data = json.loads(cleaned)
    interview_plan = plan_data if isinstance(plan_data, list) else plan_data.get("questions", [])

    normalized: List[Dict[str, Any]] = []
    for idx, item in enumerate(interview_plan):
        if not isinstance(item, dict):
            continue
        normalized.append(
            {
                "id": item.get("id", idx + 1),
                "topic": item.get("topic") or "综合考察",
                "content": item.get("content") or item.get("question") or "请结合你的经历谈谈你的理解。",
                "type": item.get("type") or "tech",
                "hint": item.get("hint") or "",
            }
        )
    return normalized


def _save_plan_to_db(session_id: int, plan: List[Dict[str, Any]]) -> None:
    db = SessionLocal()
    try:
        sess = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
        if sess:
            sess.interview_plan = plan
            db.commit()
    except Exception as e:
        logger.error("[Planner] 保存面试计划到数据库失败: %s", e)
        db.rollback()
    finally:
        db.close()


async def _generate_hints_async(
    session_id: int,
    interview_plan: List[Dict[str, Any]],
    api_config: Optional[Dict[str, Any]] = None,
) -> None:
    """Background task: generate 50-100 char guiding hints per question via Fast LLM."""
    try:
        fast_llm = llms.get_llm_for_request(api_config, channel="fast", temperature=0.5, max_tokens=2048)
        questions_text = "\n".join(
            f"{i + 1}. [{q.get('topic', '')}] {q.get('content', '')}"
            for i, q in enumerate(interview_plan)
        )
        prompt = f"""你是一位面试辅导专家。以下是面试官将要问候选人的问题列表。
请为每道题目生成简洁的回答思路提示，帮助候选人组织回答结构。

【面试问题列表】：
{questions_text}

要求：
1. 每道题提示控制在 50-100 字
2. 包含：回答角度、核心要点、可举例的方向（如 STAR 法则 / 架构权衡）
3. 不要直接给完整答案，而是引导思路

请严格输出纯 JSON（不要包含 markdown 代码块）：
{{
  "hints": [
    "第1题的回答提示...",
    "第2题的回答提示..."
  ]
}}"""
        resp = await fast_llm.ainvoke(prompt)
        raw_text = resp.content if hasattr(resp, "content") else str(resp)
        hints_data = json.loads(_strip_json_fences(raw_text))
        hints_list = hints_data.get("hints", [])

        updated_plan = []
        for i, q in enumerate(interview_plan):
            q_copy = dict(q)
            q_copy["hint"] = hints_list[i] if i < len(hints_list) and hints_list[i] else "建议结合具体项目场景，按「背景-方案-关键决策-量化结果」结构作答。"
            updated_plan.append(q_copy)

        _save_plan_to_db(session_id, updated_plan)
        logger.info("[HintGenerator] 会话 %s 回答提示已生成并落库", session_id)
    except Exception as e:
        logger.warning("[HintGenerator] 异步生成回答提示失败: %s", e)


async def generate_interview_plan(
    resume: str,
    job_description: str,
    company_info: str,
    max_questions: int,
    api_config: Optional[Dict[str, Any]] = None,
    round_type: str = "tech_initial",
    round_index: int = 1,
    previous_profile: Optional[Dict[str, Any]] = None,
    previous_questions: Optional[List[str]] = None,
    session_id: Optional[int] = None,
    save_to_db: bool = True,
    generate_hints: bool = True,
) -> List[Dict[str, Any]]:
    """Generate customized interview plan via Smart LLM with graceful fallback."""
    try:
        smart_llm = llms.get_llm_for_request(api_config, channel="smart", temperature=0.7)
        prompt = build_planner_prompt(
            resume=resume,
            job_description=job_description,
            company_info=company_info,
            max_questions=max_questions,
            round_type=round_type,
            round_index=round_index,
            previous_profile=previous_profile,
            previous_questions=previous_questions,
        )
        response = await smart_llm.ainvoke(prompt)
        response_text = response.content if hasattr(response, "content") else str(response)
        interview_plan = parse_plan_response(response_text)

        if not interview_plan:
            raise ValueError("LLM 返回了空题单")

        if len(interview_plan) > max_questions:
            interview_plan = interview_plan[:max_questions]
    except Exception as e:
        logger.error("[Planner] 生成面试计划失败，使用兜底题单: %s", e)
        interview_plan = [dict(q, hint="") for q in DEFAULT_QUESTIONS[:max_questions]]

    if save_to_db and session_id is not None:
        _save_plan_to_db(session_id, interview_plan)
        if generate_hints:
            asyncio.create_task(_generate_hints_async(session_id, interview_plan, api_config))

    return interview_plan
