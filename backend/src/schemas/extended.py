from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from src.schemas.interview import QuestionOut


# ================= Game =================

class GameLevelOut(BaseModel):
    id: int
    name: str
    title: str
    description: str
    difficulty: str
    difficulty_label: str
    interviewer_role: str
    company_type: str
    interview_type: str
    question_count: int
    time_limit_minutes: int
    reward: str
    skills: List[str] = Field(default_factory=list)
    objectives: List[str] = Field(default_factory=list)
    unlock_after_level_id: Optional[int] = None
    icon: str
    background: str
    status: str = "待解锁"  # 已解锁 / 已通关 / 待解锁
    progress: int = 0
    attempts: int = 0
    best_score: float = 0.0
    total_time_seconds: int = 0
    questions_answered: int = 0
    questions_correct: int = 0
    badge: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class GameOverviewOut(BaseModel):
    completed_levels: int
    total_levels: int
    total_attempts: int
    total_questions_answered: int
    accuracy_rate: int
    total_time_minutes: int
    total_score: int
    levels: List[GameLevelOut]


class GameLevelDetailOut(GameLevelOut):
    questions: List[QuestionOut] = Field(default_factory=list)


class GameAnswerItem(BaseModel):
    question_id: Optional[int] = None
    question_text: str = ""
    answer: str = ""
    duration_seconds: int = 0


class GameSubmitRequest(BaseModel):
    answers: List[GameAnswerItem]
    total_time_seconds: int = 0


class GameSubmitResultOut(BaseModel):
    level_id: int
    score: float
    passed: bool
    correct_count: int
    total_questions: int
    badge: Optional[str] = None
    unlocked_next_level_id: Optional[int] = None
    unlocked_achievements: List[str] = Field(default_factory=list)
    item_feedbacks: List[Dict[str, Any]] = Field(default_factory=list)


class AchievementOut(BaseModel):
    id: int
    code: str
    name: str
    description: str
    icon: str
    points: int
    unlocked: bool = False
    progress: int = 0
    unlocked_at: Optional[datetime] = None


class LeaderboardEntryOut(BaseModel):
    rank: int
    name: str
    score: int
    avatar: str = "🧑‍💻"
    completed_levels: int = 0
    is_current_user: bool = False


# ================= Community =================

class PostCommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


class PostCommentOut(BaseModel):
    id: int
    post_id: int
    author_name: str
    content: str
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class CommunityPostCreate(BaseModel):
    post_type: str = "经验分享"
    content: str = Field(min_length=1, max_length=5000)
    is_anonymous: bool = False
    topic_id: Optional[int] = None
    report_session_id: Optional[int] = None


class CommunityPostOut(BaseModel):
    id: int
    author_name: str
    author_avatar: str
    post_type: str
    topic_id: Optional[int] = None
    content: str
    is_anonymous: bool = False
    report_session_id: Optional[int] = None
    likes: int = 0
    comments_count: int = 0
    liked: bool = False
    bookmarked: bool = False
    created_at: Optional[datetime] = None
    comments: List[PostCommentOut] = Field(default_factory=list)


class CommunityTopicOut(BaseModel):
    id: int
    title: str
    description: str = ""
    post_count: int = 0
    participant_count: int = 0
    model_config = ConfigDict(from_attributes=True)


class FollowRequest(BaseModel):
    target_name: str


class WisdomCourseOut(BaseModel):
    id: int
    title: str
    category: str
    level: str
    duration: str
    rating: float
    students: int
    description: str
    modules: List[str] = Field(default_factory=list)
    completed_modules: List[int] = Field(default_factory=list)
    progress: int = 0


class CourseProgressUpdate(BaseModel):
    completed_modules: List[int]


# ================= Resumes =================

class ResumeDiagnoseRequest(BaseModel):
    resume_id: Optional[int] = None
    name: Optional[str] = None
    major: Optional[str] = None
    school: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    experience: Optional[str] = ""
    projects: Optional[str] = ""
    target_position: Optional[str] = "前端开发工程师"


class ResumeOut(BaseModel):
    id: int
    filename: str
    file_size: int = 0
    extracted_text: str = ""
    summary: str = ""
    overall_score: float = 0.0
    diagnosis_result: Dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ================= Jobs =================

class JobPostingOut(BaseModel):
    id: int
    title: str
    company: str
    matchRate: int
    salary: str
    location: str
    experience: str
    education: str
    jobType: str
    logo: str
    tags: List[str] = Field(default_factory=list)
    description: str
    responsibilities: List[str] = Field(default_factory=list)
    requirements: List[str] = Field(default_factory=list)
    benefits: List[str] = Field(default_factory=list)
    companyInfo: str
    publishDate: str
    deadline: str
    isFavorite: bool = False
    isApplied: bool = False


class JobApplyRequest(BaseModel):
    resume_id: Optional[int] = None
    note: str = ""


class JobApplicationOut(BaseModel):
    id: int
    job_id: int
    job_title: str
    company: str
    status: str
    note: str = ""
    created_at: Optional[datetime] = None


# ================= Practice & Profile Summary =================

class PracticeQuestionSubmitItem(BaseModel):
    question_id: int
    answer: str = ""


class PracticeSubmitRequest(BaseModel):
    bank_id: Optional[int] = None
    path_name: str = ""
    answers: List[PracticeQuestionSubmitItem]


class PracticeSubmitResultOut(BaseModel):
    attempt_id: int
    total_questions: int
    correct_count: int
    score: float
    wrong_recorded: int
    details: List[Dict[str, Any]]


class ProfileAbilitySummaryOut(BaseModel):
    total_interviews: int
    average_score: float
    certifications_count: int
    radar_indicators: List[Dict[str, Any]]
    current_scores: List[int]
    required_scores: List[int]
    gap_skills: List[Dict[str, Any]]
    strengths: List[Dict[str, Any]]
    favorite_bank_ids: List[int]


class ResourceInteractRequest(BaseModel):
    action: str = Field(pattern="^(like|bookmark)$")
