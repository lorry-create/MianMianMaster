from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


JOB_TITLE_LABELS = {
    "frontend": "高级前端开发工程师",
    "backend": "后端架构师 (Java/Go)",
    "product": "资深产品经理",
    "ai": "AI 算法工程师",
    "uiux": "UI/UX 设计师",
    "marketing": "市场营销专家",
}

MBTI_CAREER_FIT = {
    "ESTJ": ["项目经理", "技术总监", "团队负责人"],
    "ENTJ": ["技术领导者", "创业", "高级管理层"],
    "ISTJ": ["系统架构师", "质量保证", "技术文档专家"],
    "INTJ": ["技术专家", "解决方案架构师", "技术战略师"],
    "ESFJ": ["技术支持", "团队协调", "技术培训"],
    "ENFJ": ["技术培训", "产品管理", "用户体验"],
    "ISFJ": ["技术文档", "用户体验", "技术支持"],
    "INFJ": ["产品设计", "技术战略", "创新顾问"],
    "ESTP": ["技术销售", "技术咨询", "现场工程师"],
    "ENTP": ["创新工程师", "技术创业者", "解决方案专家"],
    "ISTP": ["系统工程师", "网络安全专家", "硬件工程师"],
    "INTP": ["研究工程师", "算法专家", "系统架构师"],
    "ESFP": ["前端开发", "用户界面设计", "技术培训"],
    "ENFP": ["产品经理", "技术创意", "用户体验设计"],
    "ISFP": ["UI/UX设计", "创意开发", "游戏开发"],
    "INFP": ["技术教育", "社会 impact 技术", "产品设计"],
}


def _extract_keywords(text: str, tags: Optional[List[str]] = None) -> List[str]:
    keywords: List[str] = []
    if tags:
        for tag in tags:
            t = str(tag).strip()
            if len(t) >= 2:
                keywords.append(t)
    # Extract English technical terms and Chinese phrases
    en_terms = re.findall(r"[A-Za-z][A-Za-z0-9_+#.-]{1,}", text or "")
    zh_terms = re.findall(r"[\u4e00-\u9fff]{2,6}", text or "")
    stopwords = {
        "什么", "如何", "怎么", "以及", "一个", "可以", "包括", "通过", "使用",
        "进行", "需要", "应该", "方法", "问题", "方面", "主要", "常见", "比较",
        "区别", "原理", "作用", "优缺点", "请解释", "请结合", "举例说明",
    }
    for term in en_terms:
        if term.lower() not in {k.lower() for k in keywords}:
            keywords.append(term)
    for term in zh_terms:
        if term not in stopwords and term not in keywords:
            keywords.append(term)
    return keywords[:20]


def evaluate_interview_answer(
    question_text: str,
    answer: str,
    standard_answer: str = "",
    tags: Optional[List[str]] = None,
    question_type: str = "technical",
    difficulty: str = "medium",
    duration_seconds: int = 0,
) -> Dict[str, Any]:
    """Deterministic multi-factor evaluator for interview answers."""
    clean_answer = (answer or "").strip()
    if not clean_answer:
        return {
            "score": 40.0,
            "fluency_score": 45,
            "logic_score": 40,
            "keywords_matched": [],
            "feedback": "本题未作答或回答过短。建议结合核心原理与个人项目实践，分点阐述你的思考过程。",
        }

    length = len(clean_answer)
    # 1. Content depth by length (0-30 pts)
    if length >= 180:
        length_score = 30.0
    elif length >= 100:
        length_score = 26.0
    elif length >= 50:
        length_score = 20.0
    elif length >= 20:
        length_score = 14.0
    else:
        length_score = 8.0

    # 2. Structure & logic markers (0-20 pts)
    structure_markers = [
        "首先", "其次", "最后", "第一", "第二", "第三", "1.", "2.", "3.", "1、", "2、",
        "总结", "例如", "比如", "因为", "所以", "对比", "优点", "缺点", "场景", "项目",
        "STAR", "背景", "任务", "行动", "结果",
    ]
    structure_hits = sum(1 for m in structure_markers if m.lower() in clean_answer.lower())
    structure_score = min(20.0, 8.0 + structure_hits * 3.0)

    # 3. Keyword coverage against standard answer & tags (0-35 pts)
    candidate_keywords = _extract_keywords(f"{standard_answer} {question_text}", tags)
    matched: List[str] = []
    answer_lower = clean_answer.lower()
    for kw in candidate_keywords:
        if kw.lower() in answer_lower:
            matched.append(kw)

    if candidate_keywords:
        coverage = len(matched) / max(1, min(len(candidate_keywords), 8))
        keyword_score = min(35.0, 12.0 + coverage * 23.0)
    else:
        keyword_score = 22.0

    # 4. Base professionalism & pacing (0-15 pts)
    base_score = 12.0
    if 10 <= duration_seconds <= 180:
        base_score = 15.0
    elif duration_seconds > 180:
        base_score = 13.0

    # Slight difficulty adjustment
    diff_adjust = {"easy": 2.0, "medium": 0.0, "hard": -1.5}.get(difficulty, 0.0)
    total = round(max(45.0, min(98.0, length_score + structure_score + keyword_score + base_score + diff_adjust)), 1)

    fluency_score = int(max(50, min(98, round(55 + length_score + (base_score - 8)))))
    logic_score = int(max(50, min(98, round(52 + structure_score * 1.8 + min(len(matched), 5) * 2))))

    # Generate tailored Chinese feedback
    feedback_parts: List[str] = []
    if total >= 88:
        feedback_parts.append("回答非常出色，核心要点覆盖全面且表达逻辑清晰。")
    elif total >= 78:
        feedback_parts.append("回答较为扎实，能抓住问题主干，具备较好的专业理解。")
    elif total >= 65:
        feedback_parts.append("回答基本切题，但在技术细节深度和结构化表达上仍有提升空间。")
    else:
        feedback_parts.append("回答相对简略，缺少关键知识点与具体实例支撑。")

    if matched:
        feedback_parts.append(f"命中核心关键词：{'、'.join(matched[:5])}。")
    else:
        feedback_parts.append("建议在回答中明确提及核心术语、底层机制或方法论。")

    if structure_hits < 2:
        if question_type == "behavioral":
            feedback_parts.append("建议使用 STAR 法则（情境-任务-行动-结果）组织回答，并量化最终成果。")
        else:
            feedback_parts.append("建议采用“总-分-总”或分点论述方式，并结合真实项目案例增强说服力。")

    return {
        "score": total,
        "fluency_score": fluency_score,
        "logic_score": logic_score,
        "keywords_matched": matched[:8],
        "feedback": " ".join(feedback_parts),
    }


def generate_interview_report_data(
    job_title: str,
    mode: str,
    answers: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Aggregate per-question evaluations into a structured multi-dimensional report."""
    if not answers:
        avg_score = 72.0
    else:
        avg_score = round(sum(float(a.get("score", 70.0)) for a in answers) / len(answers), 1)

    answered_non_empty = [a for a in answers if (a.get("answer") or "").strip()]
    avg_len = (
        sum(len((a.get("answer") or "").strip()) for a in answered_non_empty) / len(answered_non_empty)
        if answered_non_empty
        else 0
    )

    # Derive sub-scores deterministically from real answer performance
    technical_score = round(min(98.0, max(50.0, avg_score + (3.0 if mode == "technical" else -1.5))), 1)
    behavioral_score = round(min(98.0, max(50.0, avg_score + (3.5 if mode == "behavioral" else -2.5))), 1)
    communication_score = round(min(98.0, max(52.0, avg_score + (4.0 if avg_len >= 80 else -2.0))), 1)
    problem_solving_score = round(min(98.0, max(50.0, avg_score + (2.0 if mode == "pressure" else 1.0))), 1)
    depth_score = round(min(98.0, max(48.0, avg_score - 2.0 + min(6.0, avg_len / 40.0))), 1)
    teamwork_score = round(min(98.0, max(52.0, (behavioral_score + communication_score) / 2.0)), 1)

    overall = round(
        technical_score * 0.30
        + problem_solving_score * 0.25
        + communication_score * 0.25
        + behavioral_score * 0.20,
        1,
    )

    percentile = int(max(10, min(98, round(overall * 0.96))))
    top_pct = max(2, 100 - percentile)
    ranking = f"TOP {top_pct}%"

    job_label = JOB_TITLE_LABELS.get(job_title, job_title or "目标岗位")

    dimensions = [
        {"name": "专业技术", "score": technical_score, "comment": "考察岗位核心知识与原理掌握程度"},
        {"name": "问题解决", "score": problem_solving_score, "comment": "考察拆解复杂问题与方案权衡能力"},
        {"name": "项目深度", "score": depth_score, "comment": "考察结合真实场景与底层细节的深度"},
        {"name": "沟通表达", "score": communication_score, "comment": "考察回答条理性、清晰度与结构化表达"},
        {"name": "行为素养", "score": behavioral_score, "comment": "考察职业态度、复盘意识与抗压韧性"},
        {"name": "团队协作", "score": teamwork_score, "comment": "考察跨角色协同与推进落地的能力"},
    ]

    strengths: List[str] = []
    weaknesses: List[str] = []
    suggestions: List[str] = []

    for dim in sorted(dimensions, key=lambda d: d["score"], reverse=True):
        if dim["score"] >= 80 and len(strengths) < 4:
            strengths.append(f"{dim['name']}表现突出（{dim['score']}分），在{job_label}面试中具备明显竞争优势。")
        elif dim["score"] < 78 and len(weaknesses) < 4:
            weaknesses.append(f"{dim['name']}相对薄弱（{dim['score']}分），建议结合高频题进行专项强化。")

    if not strengths:
        strengths = [
            f"能够完整完成 {job_label} 模拟面试流程，具备良好的面试基础。",
            "表达具备一定逻辑性，能够围绕题目展开思考。",
        ]
    if not weaknesses:
        weaknesses = [
            "高难度拓展追问的深度仍有进一步打磨空间。",
            "部分回答可补充更多量化指标与真实项目落地细节。",
        ]

    if mode == "technical":
        suggestions.append(f"针对 {job_label} 核心考点，梳理底层原理与架构权衡，准备 2-3 个可深度追问的代表项目。")
    elif mode == "behavioral":
        suggestions.append("复盘过往协作与冲突经历，按 STAR 法则精炼案例，突出个人主导贡献与量化结果。")
    else:
        suggestions.append("在高压追问场景下先稳住节奏、拆解核心矛盾，用结构化结论先行的方式给出可行方案。")

    suggestions.extend([
        "针对本次评分低于 80 分的题目加入错题本，对照标准解析进行二次口述复盘。",
        "答题时采用“核心结论 -> 原理解析 -> 项目实战 -> 权衡优化”四段式结构，提升面试官认可度。",
    ])

    summary = (
        f"本次 {job_label}（{mode} 模式）模拟面试共完成 {len(answers)} 道题目，"
        f"综合评分 {overall} 分（{ranking}）。"
        f"整体表现{'优秀，已达到目标岗位较高匹配水准' if overall >= 85 else '良好，核心基础稳健但仍有冲刺空间' if overall >= 72 else '处于夯实阶段，建议结合报告逐题复盘强化'}。"
    )

    return {
        "job_title": job_label,
        "mode": mode,
        "overall_score": overall,
        "technical_score": technical_score,
        "behavioral_score": behavioral_score,
        "communication_score": communication_score,
        "problem_solving_score": problem_solving_score,
        "percentile": percentile,
        "ranking": ranking,
        "summary": summary,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": suggestions,
        "dimensions": dimensions,
    }


# ================= Assessment Scoring (Ported from src/utils/assessment.ts) =================

def calculate_assessment_result(
    questions: List[Dict[str, Any]],
    answers: List[Any],
    assessment_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Exact Python port of frontend assessment.ts calculateAssessmentResult."""
    total_possible_score = 0.0
    for q in questions:
        q_type = q.get("type") or q.get("question_type", "single")
        options = q.get("options") or []
        weight = float(q.get("weight", 1.0))
        if q_type == "single":
            max_opt = max((float(opt.get("score", 0) or 0) for opt in options), default=0.0)
            total_possible_score += max_opt * weight
        elif q_type == "multiple":
            max_opt = sum(float(opt.get("score", 1) if opt.get("score") is not None else 1) for opt in options)
            total_possible_score += max_opt * weight
        elif q_type == "scale":
            total_possible_score += 5.0 * weight
        else:
            total_possible_score += weight

    score = 0.0
    category_scores: Dict[str, float] = {}
    category_max_scores: Dict[str, float] = {}
    subcategory_scores: Dict[str, float] = {}
    subcategory_max_scores: Dict[str, float] = {}

    mbti_answers: List[str] = []

    for index, answer in enumerate(answers):
        if index >= len(questions):
            break
        q = questions[index]
        category = q.get("category", "综合")
        subcategory = q.get("subcategory") or ""
        q_type = q.get("type") or q.get("question_type", "single")
        options = q.get("options") or []
        weight = float(q.get("weight", 1.0))

        category_scores.setdefault(category, 0.0)
        category_max_scores.setdefault(category, 0.0)
        if subcategory:
            subcategory_scores.setdefault(subcategory, 0.0)
            subcategory_max_scores.setdefault(subcategory, 0.0)

        if q_type == "single":
            max_q = max((float(opt.get("score", 0) or 0) for opt in options), default=0.0) * weight
        elif q_type == "multiple":
            max_q = sum(float(opt.get("score", 1) if opt.get("score") is not None else 1) for opt in options) * weight
        elif q_type == "scale":
            max_q = 5.0 * weight
        else:
            max_q = weight

        category_max_scores[category] += max_q
        if subcategory:
            subcategory_max_scores[subcategory] += max_q

        q_score = 0.0
        if q_type == "single":
            selected = next((opt for opt in options if str(opt.get("value")) == str(answer)), None)
            if selected and selected.get("score") is not None:
                q_score = float(selected["score"]) * weight
        elif q_type == "multiple":
            if isinstance(answer, list):
                opt_sum = 0.0
                for val in answer:
                    opt = next((o for o in options if str(o.get("value")) == str(val)), None)
                    opt_sum += float(opt["score"]) if (opt and opt.get("score") is not None) else 1.0
                q_score = opt_sum * weight
        elif q_type == "scale":
            try:
                q_score = float(answer) * weight
            except (TypeError, ValueError):
                q_score = 0.0
        else:
            q_score = weight if answer else 0.0

        score += q_score
        category_scores[category] += q_score
        if subcategory:
            subcategory_scores[subcategory] += q_score
            if subcategory == "MBTI" and isinstance(answer, str) and answer:
                mbti_answers.append(answer)

    percentage = round((score / total_possible_score) * 100) if total_possible_score > 0 else 0

    detailed_scores: Dict[str, int] = {
        cat: round((category_scores[cat] / (category_max_scores[cat] or 1.0)) * 100)
        for cat in category_scores
    }
    subcategory_detailed: Dict[str, int] = {
        sub: round((subcategory_scores[sub] / (subcategory_max_scores[sub] or 1.0)) * 100)
        for sub in subcategory_scores
    }

    mbti_type = "".join(mbti_answers) if len(mbti_answers) == 4 else ""

    strengths: List[str] = []
    weaknesses: List[str] = []
    skill_gaps: List[str] = []
    recommendations: List[str] = []
    career_fit: List[str] = []

    for cat, cat_score in detailed_scores.items():
        if cat_score >= 80:
            strengths.append(cat)
        elif cat_score < 60:
            weaknesses.append(cat)
            skill_gaps.append(cat)

    for sub, sub_score in subcategory_detailed.items():
        if sub_score >= 80:
            strengths.append(sub)
        elif sub_score < 60:
            weaknesses.append(sub)
            skill_gaps.append(sub)

    if assessment_type == "jobSkill":
        if percentage >= 80:
            recommendations = [
                "您的岗位技能非常出色，适合申请高级职位",
                "建议专注于技术深度的进一步提升",
                "可以考虑成为技术团队的核心成员",
                "注重软技能的培养，为未来的管理岗位做准备",
            ]
            career_fit = ["高级工程师", "技术专家", "技术 lead"]
        elif percentage >= 60:
            recommendations = [
                "您的岗位技能良好，适合申请中级职位",
                "建议加强专业技能的深度和广度",
                "参与更多实际项目，积累实战经验",
                "注重技术文档和代码质量的提升",
            ]
            career_fit = ["中级工程师", "项目负责人", "技术顾问"]
        else:
            recommendations = [
                "您的岗位技能有待提升，建议从初级职位开始",
                "系统学习专业基础知识",
                "参与实习或培训项目，积累经验",
                "制定详细的学习计划，逐步提升技能",
            ]
            career_fit = ["初级工程师", "实习生", "技术助理"]
        if subcategory_detailed.get("前端开发", 100) < 60:
            recommendations.append("加强前端开发技能，特别是现代框架的使用")
        if subcategory_detailed.get("后端开发", 100) < 60:
            recommendations.append("加强后端开发技能，特别是API设计和数据库管理")

    elif assessment_type == "psychological":
        if percentage >= 80:
            recommendations = [
                "您的职业心理素质优秀，能够应对各种工作挑战",
                "建议根据自己的性格特点选择适合的工作环境",
                "注重工作与生活的平衡，保持良好的心态",
                "利用自己的优势，在职业发展中取得更大的成就",
            ]
        elif percentage >= 60:
            recommendations = [
                "您的职业心理素质良好，但仍有提升空间",
                "建议学习压力管理技巧，提高应对挑战的能力",
                "更清楚地认识自己的职业价值观和动机",
                "建立积极的职业心态，增强职业满意度",
            ]
        else:
            recommendations = [
                "您的职业心理素质有待提升",
                "建议寻求职业咨询或心理辅导",
                "学习情绪管理和压力应对技巧",
                "重新评估自己的职业选择，找到更适合的发展方向",
            ]
        if mbti_type in MBTI_CAREER_FIT:
            career_fit.extend(MBTI_CAREER_FIT[mbti_type])

    elif assessment_type == "technical":
        if percentage >= 80:
            recommendations = [
                "您的综合技术能力优秀，是技术团队的核心资产",
                "建议专注于技术创新和领导力的提升",
                "可以尝试解决更复杂的技术挑战",
                "考虑成为技术领域的专家或导师",
            ]
            career_fit = ["技术专家", "架构师", "技术总监"]
        elif percentage >= 60:
            recommendations = [
                "您的综合技术能力良好，有很大的发展潜力",
                "建议加强技术广度和深度的平衡发展",
                "参与更多跨领域的项目，拓展技术视野",
                "注重持续学习，跟踪技术发展趋势",
            ]
            career_fit = ["高级工程师", "技术 lead", "解决方案架构师"]
        else:
            recommendations = [
                "您的综合技术能力有待提升",
                "建议系统学习基础技术知识",
                "参与实际项目，积累实战经验",
                "制定结构化的学习计划，逐步提升技术水平",
            ]
            career_fit = ["初级工程师", "技术助理", "实习生"]
        for key, msg in [
            ("技术广度", "拓展技术视野，了解不同领域的技术"),
            ("技术深度", "加深专业领域的技术深度，成为领域专家"),
            ("问题解决", "加强问题解决能力的培养，多参与挑战性项目"),
            ("持续学习", "建立持续学习的习惯，跟踪技术发展趋势"),
        ]:
            if key in subcategory_detailed and subcategory_detailed[key] < 60:
                recommendations.append(msg)

    elif assessment_type == "learningPlan":
        recommendations = [
            "根据您的学习目标和时间投入，制定个性化的学习计划",
            "选择适合自己的学习方式，提高学习效率",
            "建立学习习惯，保持持续学习的动力",
            "定期评估学习效果，调整学习计划",
        ]
        if subcategory_detailed.get("学习时间", 100) < 60:
            recommendations.append("合理安排学习时间，提高时间利用效率")
        if subcategory_detailed.get("学习目标", 0) >= 80:
            recommendations.append("您的学习目标明确，建议制定详细的学习路径")
        else:
            recommendations.append("建议更明确地定义学习目标，提高学习的针对性")

    else:
        if percentage >= 80:
            recommendations = [
                "您的综合能力优秀，可以考虑申请高级职位",
                "建议专注于技术深度和领导力的提升",
                "可以尝试挑战更复杂的项目和技术难题",
                "考虑成为团队的技术骨干或领导者",
            ]
            career_fit = ["高级工程师", "技术专家", "技术管理者"]
        elif percentage >= 60:
            recommendations = [
                "您的能力良好，可以考虑申请中级职位",
                "建议加强技术广度和项目经验",
                "注重软技能的培养，尤其是沟通和团队协作",
                "可以尝试主导一些小型项目，积累经验",
            ]
            career_fit = ["中级工程师", "项目负责人", "技术顾问"]
        else:
            recommendations = [
                "您的能力有待提升，建议从初级职位开始",
                "系统学习基础技术知识",
                "参与更多实际项目，积累经验",
                "注重基础知识的扎实掌握",
            ]
            career_fit = ["初级工程师", "实习生", "技术助理"]

    result = {
        "score": round(score, 2),
        "percentage": percentage,
        "totalPossibleScore": round(total_possible_score, 2),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "recommendations": recommendations,
        "personalityType": mbti_type,
        "careerFit": career_fit,
        "skillGaps": skill_gaps,
        "detailedScores": detailed_scores,
    }
    result["learningPlan"] = generate_learning_plan(result)
    return result


def generate_learning_plan(assessment_result: Dict[str, Any]) -> Dict[str, Any]:
    plan: Dict[str, Any] = {
        "title": "个性化学习计划",
        "duration": "8周",
        "focusAreas": [],
        "weeklyPlan": [],
        "resources": [],
    }
    weaknesses = assessment_result.get("weaknesses") or []
    mapping = [
        ("技术能力", "技术能力提升", 3, "系统学习核心技术知识", ["官方文档", "在线课程", "技术书籍"]),
        ("岗位技能", "核心岗位技能夯实", 3, "完成目标岗位核心框架与工程实践", ["官方指南", "岗位专项题库"]),
        ("综合技术", "综合技术广度与深度提升", 3, "攻克系统设计与复杂问题排查", ["架构设计案例", "开源项目实战"]),
        ("项目经验", "项目经验积累", 3, "参与实际项目或开源项目", ["GitHub", "项目实战课程"]),
        ("软技能", "软技能培养", 2, "提升沟通和团队协作能力", ["沟通技巧书籍", "团队协作课程"]),
        ("职业心理", "职场抗压与心态调适", 2, "建立压力管理机制与职业动机梳理", ["职业心理指南", "模拟压力面试"]),
        ("职业倾向", "职业规划", 2, "明确职业目标和发展路径", ["职业规划书籍", "行业导师"]),
    ]
    week = 1
    for key, area, span, desc, res in mapping:
        if key in weaknesses:
            plan["focusAreas"].append(area)
            plan["weeklyPlan"].append(f"第{week}-{week + span - 1}周：{desc}")
            plan["resources"].extend(res)
            week += span

    if not plan["focusAreas"]:
        plan["focusAreas"] = ["核心技能进阶", "模拟面试冲刺"]
        plan["weeklyPlan"] = [
            "第1-3周：深入巩固核心技术原理与高频面试考点",
            "第4-6周：每周完成 2 次全真 AI 模拟面试并复盘报告",
        ]
        plan["resources"] = ["岗位专属题库", "AI 模拟面试实战", "知识库精选专题"]
        week = 7

    plan["duration"] = f"{max(1, week - 1)}周"
    return plan
