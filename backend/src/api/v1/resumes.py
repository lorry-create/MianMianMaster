import os
import re
import uuid
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session
from src.api.deps import get_db, get_current_active_user
from src.core.audit import log_audit
from src.models.extended import Resume
from src.models.user import User as UserModel
from src.schemas.extended import ResumeDiagnoseRequest, ResumeOut

router = APIRouter()

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "uploads")


def _analyze_resume_text(text: str, skills: List[str], filename: str = "") -> Dict[str, Any]:
    """Deterministic multi-dimensional resume analyzer."""
    corpus = f"{text} {' '.join(skills)} {filename}".lower()

    role_keywords = {
        "前端开发工程师": ["vue", "react", "typescript", "javascript", "html", "css", "vite", "webpack", "前端"],
        "后端开发工程师": ["java", "python", "go", "fastapi", "spring", "mysql", "redis", "docker", "微服务", "后端"],
        "全栈开发工程师": ["node", "react", "vue", "python", "sql", "api", "全栈", "docker"],
        "AI算法工程师": ["pytorch", "tensorflow", "transformer", "llm", "机器学习", "深度学习", "算法", "python"],
        "产品经理": ["prd", "用户调研", "数据分析", "roadmap", "增长", "产品", "原型"],
    }

    match_rate: Dict[str, int] = {}
    for role, kws in role_keywords.items():
        hits = sum(1 for k in kws if k in corpus)
        rate = min(96, 55 + hits * 8)
        match_rate[role] = rate

    best_role = max(match_rate, key=match_rate.get)
    has_quantified = bool(re.search(r"\d+\s*%|提升|降低|优化|万|千|倍", text))
    skill_score = min(96, 65 + len(skills) * 5 + (10 if match_rate[best_role] >= 75 else 0))
    project_score = 88 if len(text) >= 120 else (76 if len(text) >= 40 else 68)
    quant_score = 90 if has_quantified else 66
    overall = round((skill_score * 0.4 + project_score * 0.35 + quant_score * 0.25), 1)

    strengths = [
        {"name": "技术栈匹配度", "score": skill_score},
        {"name": "项目经历完整度", "score": project_score},
        {"name": "岗位契合度", "score": match_rate[best_role]},
    ]
    weaknesses = []
    if not has_quantified:
        weaknesses.append({"name": "项目成果量化不足", "score": quant_score})
    if len(skills) < 4:
        weaknesses.append({"name": "核心技能标签覆盖面偏窄", "score": 68})
    if len(text) < 120:
        weaknesses.append({"name": "项目背景与个人职责描述偏简略", "score": 70})
    if not weaknesses:
        weaknesses.append({"name": "高阶架构亮点可进一步突出", "score": 78})

    suggestions = [
        f"当前简历与「{best_role}」匹配度最高（{match_rate[best_role]}%），建议将该岗位核心关键词置于简历前 1/3 区域。",
        "使用 STAR 法则量化项目成果（例如：首屏加载时间降低 35%、接口 QPS 提升 2 倍）。",
        "将掌握的技能按熟练度分层标注（精通 / 熟练 / 了解），并确保每个技能都有对应项目支撑。",
        "针对简历中写到的核心项目提前在“面试实战”中进行 2 轮深度追问模拟。",
    ]

    summary = (
        f"AI 已完成简历解析（综合评分 {overall} 分）：您在 {', '.join(skills[:4]) or '核心专业技能'} 方向表现突出，"
        f"最契合「{best_role}」（匹配度 {match_rate[best_role]}%）。"
    )

    return {
        "overallScore": overall,
        "summary": summary,
        "bestRole": best_role,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": suggestions,
        "matchRate": match_rate,
    }


@router.post("/upload", response_model=ResumeOut)
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    raw = await file.read()
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="简历文件不能超过 10MB")

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    safe_name = f"{current_user.id}_{uuid.uuid4().hex[:8]}_{os.path.basename(file.filename or 'resume.txt')}"
    save_path = os.path.join(UPLOAD_DIR, safe_name)
    with open(save_path, "wb") as f:
        f.write(raw)

    # Extract text cleanly using PyMuPDF (PDF), python-docx (DOCX), or UTF-8/GBK text decoding
    from src.core.ai_interview.resume_parser import extract_resume_text_from_bytes
    extracted = extract_resume_text_from_bytes(raw, filename=file.filename or "")[:12000]

    user_skills = current_user.skills if isinstance(current_user.skills, list) else []
    diagnosis = _analyze_resume_text(extracted, user_skills, filename=file.filename or "")

    resume = Resume(
        user_id=current_user.id,
        filename=file.filename or "resume",
        file_path=save_path,
        file_size=len(raw),
        content_type=file.content_type or "application/octet-stream",
        extracted_text=extracted,
        summary=diagnosis["summary"],
        overall_score=diagnosis["overallScore"],
        diagnosis_result=diagnosis,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    log_audit(
        db,
        action="upload_resume",
        resource=f"resume:{resume.id}",
        user_id=current_user.id,
        request=request,
        details={"filename": resume.filename, "score": resume.overall_score},
    )
    return resume


@router.post("/diagnose", response_model=ResumeOut)
def diagnose_resume(
    payload: ResumeDiagnoseRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    if payload.resume_id:
        existing = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
        if existing:
            return existing

    skills = payload.skills or (current_user.skills if isinstance(current_user.skills, list) else [])
    combined_text = " ".join(filter(None, [
        payload.name or current_user.name,
        payload.school or current_user.school,
        payload.major or current_user.major,
        payload.experience or current_user.bio,
        payload.projects,
        payload.target_position,
    ]))
    diagnosis = _analyze_resume_text(combined_text, skills, filename="在线个人档案")

    resume = Resume(
        user_id=current_user.id,
        filename=f"{payload.name or current_user.name or current_user.username}-在线简历诊断",
        file_size=len(combined_text.encode("utf-8")),
        content_type="application/json",
        extracted_text=combined_text,
        summary=diagnosis["summary"],
        overall_score=diagnosis["overallScore"],
        diagnosis_result=diagnosis,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    log_audit(
        db,
        action="diagnose_resume",
        resource=f"resume:{resume.id}",
        user_id=current_user.id,
        request=request,
        details={"score": resume.overall_score},
    )
    return resume


@router.get("", response_model=List[ResumeOut])
def list_resumes(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    return (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .all()
    )
