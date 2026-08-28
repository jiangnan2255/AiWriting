"""MVP API 契约测试，不连接真实模型或 Qdrant。"""
from fastapi.testclient import TestClient

from src.api.app import app
from src.api.dependencies import get_assistant


class FakeVectorStore:
    def list_documents(self, **_kwargs):
        return [{
            "id": "doc-1",
            "title": "本地资料",
            "source": "local_files",
            "excerpt": "这是一段资料内容",
            "file_path": "data/local_docs/source.md",
            "file_type": ".md",
            "updated_at": 1.0,
        }]

    def delete_documents(self, document_ids):
        return len(document_ids)


class FakeSyncOrchestrator:
    async def sync(self, source=None):
        assert source == "local_files"
        return {
            "success": True,
            "total_documents": 1,
            "total_errors": 0,
            "duration": 0.01,
        }


class FakeAssistant:
    vector_store = FakeVectorStore()
    sync_orchestrator = FakeSyncOrchestrator()

    async def write_article(self, **kwargs):
        assert kwargs["use_knowledge"] is True
        return {
            "success": True,
            "final_content": "# 测试文章\n\n正文",
            "outline": [{"section": "大纲", "content": "1. 开始"}],
            "metadata": {"knowledge_sources": 1},
            "sources": [{
                "document_id": "doc-1",
                "title": "本地资料",
                "excerpt": "这是一段资料内容",
                "score": 0.91,
                "file_path": "data/local_docs/source.md",
            }],
        }

    async def revise_article(self, **kwargs):
        assert kwargs["preserve_facts"] is True
        return {
            "success": True,
            "article": "修改后的正文",
            "sources": [],
        }


app.dependency_overrides[get_assistant] = lambda: FakeAssistant()
client = TestClient(app)


def test_openapi_only_exposes_mvp_business_routes():
    paths = set(client.get("/openapi.json").json()["paths"])
    assert paths == {
        "/health",
        "/api/v1/articles/generate",
        "/api/v1/articles/revise",
        "/api/v1/knowledge/sync",
        "/api/v1/knowledge/documents",
        "/api/v1/knowledge/documents/{document_id}",
    }


def test_generate_article_returns_sources():
    response = client.post("/api/v1/articles/generate", json={
        "topic": "测试主题",
        "article_type": "article",
        "requirements": "简洁",
        "use_knowledge": True,
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["article"] == "# 测试文章\n\n正文"
    assert payload["sources"][0]["document_id"] == "doc-1"


def test_revise_article():
    response = client.post("/api/v1/articles/revise", json={
        "content": "原正文",
        "instruction": "更简洁",
        "preserve_facts": True,
    })
    assert response.status_code == 200
    assert response.json()["article"] == "修改后的正文"


def test_sync_and_manage_local_knowledge():
    sync_response = client.post("/api/v1/knowledge/sync")
    assert sync_response.status_code == 200
    assert sync_response.json()["added_or_updated"] == 1

    list_response = client.get("/api/v1/knowledge/documents")
    assert list_response.status_code == 200
    assert list_response.json()["documents"][0]["title"] == "本地资料"

    delete_response = client.delete("/api/v1/knowledge/documents/doc-1")
    assert delete_response.status_code == 200
    assert delete_response.json()["document_id"] == "doc-1"
