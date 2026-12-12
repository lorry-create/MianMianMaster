"""Tests for migrated AI Interview Agent & Voice Interview endpoints (with mocked LLM calls)."""

import asyncio
import json
import uuid
from unittest.mock import MagicMock, patch
import httpx

from src.main import app


def _make_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def _register_and_login(client: httpx.AsyncClient) -> dict:
    suffix = uuid.uuid4().hex[:8]
    username = f"ai_cand_{suffix}"
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": "Password123!",
            "name": "AI测试候选人",
            "skills": ["Vue3", "FastAPI"],
        },
    )
    assert reg.status_code == 200, reg.text
    login = await client.post("/api/v1/auth/login", data={"username": username, "password": "Password123!"})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_ai_interview_requires_auth():
    async def run():
        async with _make_client() as client:
            for path in [
                "/api/v1/ai-interview/config/status",
                "/api/v1/ai-interview/sessions",
                "/api/v1/ai-interview/profile/overall",
            ]:
                r = await client.get(path)
                assert r.status_code == 401

    asyncio.run(run())


def test_ai_interview_full_lifecycle_with_mocked_llm():
    async def run():
        async with _make_client() as client:
            headers = await _register_and_login(client)

            # 1. Config status endpoint works
            status_resp = await client.get("/api/v1/ai-interview/config/status", headers=headers)
            assert status_resp.status_code == 200
            assert "has_smart" in status_resp.json()

            # 2. Upload TXT resume using upgraded resume_parser
            up = await client.post(
                "/api/v1/resumes/upload",
                headers=headers,
                files={
                    "file": (
                        "candidate.txt",
                        "张三 高级前端工程师 精通 Vue3 TypeScript Pinia Vite，主导性能重构首屏提升40%".encode("utf-8"),
                        "text/plain",
                    )
                },
            )
            assert up.status_code == 200, up.text
            resume_data = up.json()
            assert "Vue3" in resume_data["extracted_text"]

            plan_json = json.dumps(
                {
                    "questions": [
                        {"id": 1, "topic": "自我介绍", "content": "请做一个简短自我介绍。", "type": "intro"},
                        {"id": 2, "topic": "Vue3原理", "content": "请谈谈 Vue3 响应式原理与优化。", "type": "tech"},
                        {"id": 3, "topic": "工程化", "content": "如何提升 Vite 大型项目的构建性能？", "type": "tech"},
                    ]
                },
                ensure_ascii=False,
            )
            profile_json = json.dumps(
                {
                    "professional_competence": {"score": 8.5, "evidence": "熟悉 Vue3 底层原理"},
                    "execution_results": {"score": 8.0, "evidence": "项目有明确40%性能提升"},
                    "logic_problem_solving": {"score": 8.2, "evidence": "拆解清晰"},
                    "communication": {"score": 7.8, "evidence": "表达流畅"},
                    "growth_potential": {"score": 8.4, "evidence": "关注前沿生态"},
                    "collaboration": {"score": 8.0, "evidence": "沟通配合良好"},
                    "skill_tags": ["Vue3", "TypeScript", "Vite"],
                    "overall_assessment": "综合技术基础扎实，表现优秀。",
                    "key_strengths": ["Vue3 底层理解深入", "有量化优化成果"],
                    "key_weaknesses": ["可补充更多跨端监控细节"],
                    "recommendation": "hire",
                    "confidence": 0.86,
                },
                ensure_ascii=False,
            )

            class DummyChunk:
                def __init__(self, content: str):
                    self.content = content

            async def fake_start_events(inputs, config=None, version="v1"):
                from src.core.ai_interview.planner import _save_plan_to_db

                plan = json.loads(plan_json)["questions"]
                for p in plan:
                    p["hint"] = "建议按 STAR 法则分点展开。"
                _save_plan_to_db(inputs["session_id"], plan)
                yield {
                    "event": "on_chat_model_stream",
                    "metadata": {"langgraph_node": "responder"},
                    "data": {"chunk": DummyChunk("你好，我是本轮面试官。请做一个简短自我介绍。")},
                }

            async def fake_stream_events_finish(inputs, config=None, version="v1"):
                yield {
                    "event": "on_chain_end",
                    "name": "responder",
                    "data": {"output": {"current_question_index": 3, "question_count": 3, "max_questions": 3}},
                }
                yield {
                    "event": "on_chat_model_stream",
                    "metadata": {"langgraph_node": "summary"},
                    "data": {"chunk": DummyChunk("【面试总结】整体表现扎实，综合评分 85 分。")},
                }

            dummy_graph = MagicMock()
            dummy_graph.astream_events = fake_start_events

            api_cfg = {
                "smart": {"api_key": "sk-test-smart", "base_url": "https://api.example.com/v1", "model": "test-smart"},
                "fast": {"api_key": "sk-test-fast", "base_url": "https://api.example.com/v1", "model": "test-fast"},
            }

            # 3. Start AI text interview
            with patch("src.core.ai_interview.graph.get_interview_graph", return_value=dummy_graph):
                start_resp = await client.post(
                    "/api/v1/ai-interview/start",
                    headers=headers,
                    json={
                        "resume_id": resume_data["id"],
                        "job_title": "高级前端工程师",
                        "job_description": "精通 Vue3 与 TypeScript",
                        "company_info": "字节跳动",
                        "interviewer_personality": "pressure",
                        "max_questions": 3,
                        "api_config": api_cfg,
                    },
                )
            assert start_resp.status_code == 200, start_resp.text
            start_data = start_resp.json()
            session_id = start_data["session_id"]
            assert "面试官" in start_data["first_question"]

            # 4. Hint endpoint returns stored hint
            hint_resp = await client.get(f"/api/v1/ai-interview/hint/{session_id}/0", headers=headers)
            assert hint_resp.status_code == 200
            assert hint_resp.json()["generating"] is False
            assert "STAR" in hint_resp.json()["hint"]

            # 5. List & patch (pin + rename) session
            list_resp = await client.get("/api/v1/ai-interview/sessions", headers=headers)
            assert list_resp.status_code == 200
            assert any(s["id"] == session_id for s in list_resp.json())

            patch_resp = await client.patch(
                f"/api/v1/ai-interview/sessions/{session_id}",
                headers=headers,
                json={"title": "字节前端一面实战", "pinned": True},
            )
            assert patch_resp.status_code == 200
            assert patch_resp.json()["pinned"] is True
            assert patch_resp.json()["title"] == "字节前端一面实战"

            # 6. Stream chat turn (SSE)
            dummy_graph.astream_events = fake_stream_events_finish
            with patch("src.core.ai_interview.graph.get_interview_graph", return_value=dummy_graph):
                stream_resp = await client.post(
                    "/api/v1/ai-interview/stream",
                    headers=headers,
                    json={
                        "session_id": session_id,
                        "message": "我负责了 Vue3 核心架构升级，将首屏加载时间优化了 40%。",
                        "api_config": api_cfg,
                    },
                )
            assert stream_resp.status_code == 200
            assert "面试总结" in stream_resp.text
            assert "[DONE]" in stream_resp.text

            # 7. Sync 6D profile -> verify both AI session profile AND /api/v1/reports/{session_id} work!
            from src.core.ai_interview.analysis import sync_profile_to_report

            sync_profile_to_report(
                session_id=session_id,
                profile=json.loads(profile_json),
                summary_text="整体表现扎实，综合评分 85 分。",
                qa_history=[{"question": "自我介绍", "answer": "我主导了 Vue3 架构升级。"}],
            )

            prof_resp = await client.get(f"/api/v1/ai-interview/profile/session/{session_id}", headers=headers)
            assert prof_resp.status_code == 200
            assert prof_resp.json()["success"] is True
            assert prof_resp.json()["has_report"] is True
            assert prof_resp.json()["profile"]["recommendation"] == "hire"

            rep_resp = await client.get(f"/api/v1/reports/{session_id}", headers=headers)
            assert rep_resp.status_code == 200, rep_resp.text
            assert len(rep_resp.json()["dimensions"]) == 6

            # 8. Create Round 2 (next-round)
            next_resp = await client.post(
                f"/api/v1/ai-interview/sessions/{session_id}/next-round",
                headers=headers,
                json={"max_questions": 4},
            )
            assert next_resp.status_code == 200, next_resp.text
            r2 = next_resp.json()
            assert r2["round_index"] == 2
            assert r2["round_type"] == "tech_deep"
            assert r2["parent_session_id"] == session_id

            # 9. Clone text session to voice session
            clone_resp = await client.post(
                "/api/v1/ai-voice/clone",
                headers=headers,
                json={"source_session_id": session_id},
            )
            assert clone_resp.status_code == 200, clone_resp.text
            voice_sid = clone_resp.json()["new_session_id"]
            voice_detail = await client.get(f"/api/v1/ai-interview/sessions/{voice_sid}", headers=headers)
            assert voice_detail.status_code == 200
            assert voice_detail.json()["session_type"] == "ai_voice"

            # 10. Verify persisted messages on session detail before rollback
            sess_detail = await client.get(f"/api/v1/ai-interview/sessions/{session_id}", headers=headers)
            assert sess_detail.status_code == 200
            sd = sess_detail.json()
            assert sd["updated_at"] is not None
            assert len(sd["messages"]) == 3  # opening + user answer + summary

            # 11. Rollback to 0 & regenerate opening (replaces opening cleanly)
            rb_resp = await client.post(
                "/api/v1/ai-interview/rollback",
                headers=headers,
                json={"session_id": session_id, "index": 0},
            )
            assert rb_resp.status_code == 200
            assert rb_resp.json()["success"] is True

            async def fake_regen_opening(inputs, config=None, version="v1"):
                assert len(inputs["interview_plan"]) == 3  # reuses existing plan
                yield {
                    "event": "on_chat_model_stream",
                    "metadata": {"langgraph_node": "responder"},
                    "data": {"chunk": DummyChunk("你好，这是重新生成的开场白。请介绍你的核心项目。")},
                }

            dummy_graph.astream_events = fake_regen_opening
            with patch("src.core.ai_interview.graph.get_interview_graph", return_value=dummy_graph):
                regen_resp = await client.post(
                    "/api/v1/ai-interview/start",
                    headers=headers,
                    json={
                        "session_id": session_id,
                        "max_questions": 3,
                        "api_config": api_cfg,
                    },
                )
            assert regen_resp.status_code == 200, regen_resp.text
            assert "重新生成的开场白" in regen_resp.json()["first_question"]

            after_regen = await client.get(f"/api/v1/ai-interview/sessions/{session_id}", headers=headers)
            assert after_regen.status_code == 200
            assert len(after_regen.json()["messages"]) == 1
            assert "重新生成的开场白" in after_regen.json()["messages"][0]["content"]

    asyncio.run(run())
