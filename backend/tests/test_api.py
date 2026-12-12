import uuid
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_openapi():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    openapi = client.get("/api/v1/openapi.json")
    assert openapi.status_code == 200


def test_unauthenticated_business_and_system_return_401():
    protected_endpoints = [
        "/api/v1/auth/me",
        "/api/v1/business/knowledge-graph",
        "/api/v1/business/ai-strategy",
        "/api/v1/business/interview-config",
        "/api/v1/business/interview-session",
        "/api/v1/business/agent-state",
        "/api/v1/system/config",
        "/api/v1/system/audit-log",
        "/api/v1/questions",
        "/api/v1/interview-sessions",
        "/api/v1/reports",
        "/api/v1/user-question-records",
        "/api/v1/knowledge/categories",
        "/api/v1/assessments/questions",
        "/api/v1/learning-paths",
        "/api/v1/game/levels",
        "/api/v1/game/achievements",
        "/api/v1/game/leaderboard",
        "/api/v1/community/posts",
        "/api/v1/community/courses",
        "/api/v1/resumes",
        "/api/v1/jobs",
        "/api/v1/profile/ability-summary",
    ]
    for path in protected_endpoints:
        resp = client.get(path)
        assert resp.status_code == 401, f"Expected 401 for {path}, got {resp.status_code}"


def test_seeded_demo_account_login():
    resp = client.post(
        "/api/v1/auth/login",
        data={"username": "13800138000", "password": "123456"},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers=_auth_header(token))
    assert me.status_code == 200
    assert me.json()["name"] == "张同学"
    assert isinstance(me.json()["skills"], list)


def test_full_p0_and_p1_end_to_end_flow():
    # 1. Register new user
    suffix = uuid.uuid4().hex[:8]
    username = f"candidate_{suffix}"
    email = f"{username}@example.com"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": email,
            "password": "Password123!",
            "name": "测试候选人",
            "skills": ["Vue3", "TypeScript"],
        },
    )
    assert reg.status_code == 200, reg.text
    assert reg.json()["name"] == "测试候选人"

    # 2. Login
    login = client.post(
        "/api/v1/auth/login",
        data={"username": username, "password": "Password123!"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    headers = _auth_header(token)

    # 3. Update profile (PUT /auth/me)
    upd = client.put(
        "/api/v1/auth/me",
        headers=headers,
        json={"name": "林同学", "skills": ["Vue3", "React", "FastAPI"], "school": "复旦大学"},
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "林同学"
    assert "FastAPI" in upd.json()["skills"]

    # 4. Question bank search & random draw
    banks = client.get("/api/v1/questions/banks", headers=headers)
    assert banks.status_code == 200
    assert len(banks.json()) >= 4

    q_list = client.get("/api/v1/questions?job=frontend&page=1&size=5", headers=headers)
    assert q_list.status_code == 200
    assert q_list.json()["total"] >= 5
    assert len(q_list.json()["items"]) == 5

    q_rand = client.get("/api/v1/questions/random?job=frontend&difficulty=medium&mode=technical&count=3", headers=headers)
    assert q_rand.status_code == 200
    assert len(q_rand.json()) == 3

    # 5. Start Interview Session
    sess_resp = client.post(
        "/api/v1/interview-sessions",
        headers=headers,
        json={
            "mode": "technical",
            "difficulty": "medium",
            "language": "zh",
            "job_title": "frontend",
            "count": 3,
        },
    )
    assert sess_resp.status_code == 200, sess_resp.text
    sess = sess_resp.json()
    session_id = sess["id"]
    assert sess["status"] == "in_progress"
    assert len(sess["questions"]) == 3

    # 6. Submit answers per question
    for q in sess["questions"]:
        ans_resp = client.post(
            f"/api/v1/interview-sessions/{session_id}/answers",
            headers=headers,
            json={
                "question_id": q["id"],
                "answer": "首先，在实际项目中我深入应用了相关核心原理。其次，结合缓存、异步与性能优化手段，对比不同方案的优缺点，最终将页面加载速度提升了35%。",
                "duration_seconds": 45,
            },
        )
        assert ans_resp.status_code == 200, ans_resp.text
        ans_data = ans_resp.json()
        assert 45 <= ans_data["score"] <= 100
        assert ans_data["feedback"]

    # 7. Complete session -> generate report
    comp = client.post(f"/api/v1/interview-sessions/{session_id}/complete", headers=headers)
    assert comp.status_code == 200, comp.text
    report_summary = comp.json()
    assert report_summary["session_id"] == session_id
    assert report_summary["overall_score"] > 0
    assert len(report_summary["dimensions"]) >= 4

    # 8. Read report detail & list & export
    rep_detail = client.get(f"/api/v1/reports/{session_id}", headers=headers)
    assert rep_detail.status_code == 200
    rd = rep_detail.json()
    assert rd["candidate_name"] == "林同学"
    assert len(rd["answers"]) == 3

    rep_list = client.get("/api/v1/reports", headers=headers)
    assert rep_list.status_code == 200
    assert rep_list.json()["total"] >= 1

    rep_export = client.get(f"/api/v1/reports/{session_id}/export", headers=headers)
    assert rep_export.status_code == 200
    assert "林同学" in rep_export.text

    # 9. P1: User question records (favorite & wrong)
    q_id = sess["questions"][0]["id"]
    fav = client.post(
        "/api/v1/user-question-records",
        headers=headers,
        json={"question_id": q_id, "record_type": "favorite"},
    )
    assert fav.status_code == 200
    wrong = client.post(
        "/api/v1/user-question-records",
        headers=headers,
        json={"question_id": q_id, "record_type": "wrong", "user_answer": "不太确定"},
    )
    assert wrong.status_code == 200
    wrong_id = wrong.json()["id"]

    recs = client.get("/api/v1/user-question-records?type=wrong", headers=headers)
    assert recs.status_code == 200
    assert any(r["id"] == wrong_id for r in recs.json())

    patched = client.patch(f"/api/v1/user-question-records/{wrong_id}", headers=headers, json={"status": "reviewed"})
    assert patched.status_code == 200
    assert patched.json()["status"] == "reviewed"

    # 10. P1: Knowledge base
    k_cats = client.get("/api/v1/knowledge/categories", headers=headers)
    assert k_cats.status_code == 200
    assert len(k_cats.json()) >= 3

    k_res = client.get("/api/v1/knowledge/resources", headers=headers)
    assert k_res.status_code == 200
    assert len(k_res.json()) >= 3

    # 11. P1: Assessment questions & submit (scoring.py)
    a_qs = client.get("/api/v1/assessments/questions?type=psychological", headers=headers)
    assert a_qs.status_code == 200
    assert len(a_qs.json()) == 8

    a_sub = client.post(
        "/api/v1/assessments/submit",
        headers=headers,
        json={
            "assessment_type": "psychological",
            "answers": ["2", "3", ["growth", "impact"], "3", "I", "N", "T", "J"],
        },
    )
    assert a_sub.status_code == 200, a_sub.text
    a_data = a_sub.json()
    assert a_data["personalityType"] == "INTJ"
    assert a_data["percentage"] > 0
    assert len(a_data["careerFit"]) > 0

    # 12. P1: Learning paths & step completion
    paths = client.get("/api/v1/learning-paths", headers=headers)
    assert paths.status_code == 200
    assert len(paths.json()) >= 2
    p0 = paths.json()[0]
    s0 = p0["steps"][0]
    step_upd = client.put(
        f"/api/v1/learning-paths/{p0['id']}/steps/{s0['id']}",
        headers=headers,
        json={"completed": True},
    )
    assert step_upd.status_code == 200
    assert step_upd.json()["completed"] is True

    # 13. Audit logs recorded
    logs = client.get("/api/v1/system/audit-log", headers=headers)
    assert logs.status_code == 200
    actions = {item["action"] for item in logs.json()}
    assert "login" in actions
    assert "complete_interview" in actions


def test_p2_and_p1_gap_end_to_end_flow():
    # Register fresh user
    suffix = uuid.uuid4().hex[:8]
    username = f"p2user_{suffix}"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": "Password123!",
            "name": "全量测试用户",
            "skills": ["Vue3", "TypeScript", "Python", "FastAPI"],
        },
    )
    assert reg.status_code == 200
    login = client.post("/api/v1/auth/login", data={"username": username, "password": "Password123!"})
    assert login.status_code == 200
    headers = _auth_header(login.json()["access_token"])

    # 1. Game: overview, level detail, submit & unlock level 2, achievements, leaderboard
    g_over = client.get("/api/v1/game/levels", headers=headers)
    assert g_over.status_code == 200
    levels = g_over.json()["levels"]
    assert len(levels) == 7
    assert levels[0]["status"] == "已解锁"

    lv1 = client.get(f"/api/v1/game/levels/{levels[0]['id']}", headers=headers)
    assert lv1.status_code == 200
    lv1_qs = lv1.json()["questions"]
    assert len(lv1_qs) >= 3

    g_sub = client.post(
        f"/api/v1/game/levels/{levels[0]['id']}/submit",
        headers=headers,
        json={
            "total_time_seconds": 180,
            "answers": [
                {
                    "question_id": q["id"],
                    "question_text": q["content"],
                    "answer": "首先从底层原理分析，其次结合实际项目经验说明方案对比与性能优化，最终通过量化指标验证成果。",
                    "duration_seconds": 35,
                }
                for q in lv1_qs
            ],
        },
    )
    assert g_sub.status_code == 200, g_sub.text
    g_res = g_sub.json()
    assert g_res["passed"] is True
    assert g_res["unlocked_next_level_id"] is not None

    achs = client.get("/api/v1/game/achievements", headers=headers)
    assert achs.status_code == 200
    assert any(a["unlocked"] for a in achs.json())

    lb = client.get("/api/v1/game/leaderboard", headers=headers)
    assert lb.status_code == 200
    assert len(lb.json()) >= 3

    # 2. Community: posts, create, like, bookmark, comment, topics, follow, courses
    posts = client.get("/api/v1/community/posts", headers=headers)
    assert posts.status_code == 200
    assert len(posts.json()) >= 5

    new_post = client.post(
        "/api/v1/community/posts",
        headers=headers,
        json={"post_type": "前端面试", "content": "分享我的 Vue3 面试复盘经验！", "is_anonymous": True},
    )
    assert new_post.status_code == 200
    pid = new_post.json()["id"]
    assert new_post.json()["author_name"] == "匿名同学"

    like_r = client.post(f"/api/v1/community/posts/{pid}/like", headers=headers)
    assert like_r.status_code == 200 and like_r.json()["liked"] is True

    bm_r = client.post(f"/api/v1/community/posts/{pid}/bookmark", headers=headers)
    assert bm_r.status_code == 200 and bm_r.json()["bookmarked"] is True

    cm_r = client.post(f"/api/v1/community/posts/{pid}/comments", headers=headers, json={"content": "写得真好！"})
    assert cm_r.status_code == 200

    fol_r = client.post("/api/v1/community/follow", headers=headers, json={"target_name": "面霸"})
    assert fol_r.status_code == 200 and fol_r.json()["followed"] is True

    courses = client.get("/api/v1/community/courses", headers=headers)
    assert courses.status_code == 200 and len(courses.json()) >= 4
    cid = courses.json()[0]["id"]
    c_prog = client.put(f"/api/v1/community/courses/{cid}/progress", headers=headers, json={"completed_modules": [0, 1]})
    assert c_prog.status_code == 200 and c_prog.json()["progress"] == 50

    # 3. Resumes: file upload + online diagnose + list
    up_res = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("my_resume.txt", "张三 前端开发工程师 精通 Vue3 React TypeScript 优化首屏速度提升35%".encode("utf-8"), "text/plain")},
    )
    assert up_res.status_code == 200, up_res.text
    assert up_res.json()["overall_score"] > 60
    assert "matchRate" in up_res.json()["diagnosis_result"]

    diag_res = client.post(
        "/api/v1/resumes/diagnose",
        headers=headers,
        json={"name": "全量测试用户", "skills": ["Vue3", "TypeScript", "FastAPI"], "experience": "主导核心项目优化性能提升40%"},
    )
    assert diag_res.status_code == 200
    assert diag_res.json()["overall_score"] > 60

    # 4. Jobs: list, favorite, apply, applications
    jobs_res = client.get("/api/v1/jobs", headers=headers)
    assert jobs_res.status_code == 200 and len(jobs_res.json()) >= 5
    jid = jobs_res.json()[0]["id"]

    j_fav = client.post(f"/api/v1/jobs/{jid}/favorite", headers=headers)
    assert j_fav.status_code == 200 and j_fav.json()["isFavorite"] is True

    j_app = client.post(f"/api/v1/jobs/{jid}/apply", headers=headers, json={"note": "期待加入团队"})
    assert j_app.status_code == 200 and j_app.json()["status"] == "submitted"

    apps = client.get("/api/v1/jobs/applications", headers=headers)
    assert apps.status_code == 200 and len(apps.json()) == 1

    # 5. P1 Gaps: favorite bank, practice submit, knowledge resource interact, profile ability summary
    banks = client.get("/api/v1/questions/banks", headers=headers).json()
    bid = banks[0]["id"]
    bfav = client.post(f"/api/v1/question-banks/{bid}/favorite", headers=headers)
    assert bfav.status_code == 200 and bfav.json()["favorited"] is True

    pb = client.get(f"/api/v1/practice/bank/{bid}", headers=headers)
    assert pb.status_code == 200
    p_qs = pb.json()["questions"]
    p_sub = client.post(
        "/api/v1/practice/submit",
        headers=headers,
        json={
            "bank_id": bid,
            "answers": [
                {"question_id": p_qs[0]["id"], "answer": ""},  # triggers auto wrong-book
                {"question_id": p_qs[1]["id"], "answer": "首先从核心原理分析，其次结合实际项目经验分点对比优缺点与性能优化实践。"},
            ],
        },
    )
    assert p_sub.status_code == 200
    assert p_sub.json()["wrong_recorded"] >= 1

    k_res = client.get("/api/v1/knowledge/resources", headers=headers).json()
    kid = k_res[0]["id"]
    ki = client.post(f"/api/v1/knowledge/resources/{kid}/interact", headers=headers, json={"action": "like"})
    assert ki.status_code == 200 and ki.json()["active"] is True

    prof_sum = client.get("/api/v1/profile/ability-summary", headers=headers)
    assert prof_sum.status_code == 200
    assert bid in prof_sum.json()["favorite_bank_ids"]

