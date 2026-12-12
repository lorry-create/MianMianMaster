from sqlalchemy import inspect, text
from src.db.database import Base, engine, SessionLocal, is_sqlite
from src.models import user, business, system, extended  # noqa: F401
from src.db.seed import seed_database
from src.db.seed_extended import seed_extended_data


def _ensure_sqlite_columns() -> None:
    """Safely add newly introduced columns to existing local SQLite tables without losing data."""
    if not is_sqlite:
        return

    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())

    migrations = {
        "users": [
            ("name", "VARCHAR DEFAULT ''"),
            ("avatar", "VARCHAR DEFAULT ''"),
            ("skills", "JSON DEFAULT '[]'"),
            ("major", "VARCHAR DEFAULT ''"),
            ("grade", "VARCHAR DEFAULT ''"),
            ("school", "VARCHAR DEFAULT ''"),
            ("phone", "VARCHAR DEFAULT ''"),
            ("bio", "TEXT DEFAULT ''"),
        ],
        "interview_configs": [
            ("mode", "VARCHAR DEFAULT 'technical'"),
            ("difficulty", "VARCHAR DEFAULT 'medium'"),
            ("language", "VARCHAR DEFAULT 'zh'"),
            ("job_title", "VARCHAR DEFAULT 'frontend'"),
        ],
        "interview_sessions": [
            ("session_type", "VARCHAR DEFAULT 'classic'"),
            ("title", "VARCHAR DEFAULT ''"),
            ("mode", "VARCHAR DEFAULT 'technical'"),
            ("difficulty", "VARCHAR DEFAULT 'medium'"),
            ("language", "VARCHAR DEFAULT 'zh'"),
            ("job_title", "VARCHAR DEFAULT 'frontend'"),
            ("company", "VARCHAR DEFAULT '面面俱到 AI 模拟面试'"),
            ("question_ids", "JSON DEFAULT '[]'"),
            ("total_duration_seconds", "INTEGER DEFAULT 0"),
            ("updated_at", "DATETIME"),
            ("resume_id", "INTEGER"),
            ("resume_filename", "VARCHAR"),
            ("resume_content", "TEXT"),
            ("job_description", "TEXT"),
            ("company_info", "VARCHAR"),
            ("interviewer_personality", "VARCHAR DEFAULT 'friendly'"),
            ("interview_plan", "JSON"),
            ("question_count", "INTEGER DEFAULT 0"),
            ("max_questions", "INTEGER DEFAULT 5"),
            ("pinned", "BOOLEAN DEFAULT 0"),
            ("series_id", "VARCHAR"),
            ("round_index", "INTEGER DEFAULT 1"),
            ("round_type", "VARCHAR DEFAULT 'tech_initial'"),
            ("parent_session_id", "INTEGER"),
            ("candidate_profile", "JSON"),
        ],
    }

    with engine.begin() as conn:
        for table, cols in migrations.items():
            if table not in table_names:
                continue
            existing_cols = {c["name"] for c in inspector.get_columns(table)}
            for col_name, col_def in cols:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))


def init_db() -> None:
    """Create tables, apply lightweight SQLite column upgrades, and run idempotent seed."""
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()
    db = SessionLocal()
    try:
        seed_database(db)
        seed_extended_data(db)
    finally:
        db.close()
