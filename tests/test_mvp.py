import asyncio
import io
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient
from google.generativeai import protos

from app.main import app
from app.api import routes, agent_routes
from app.services import rag_service, url_service, vector_service

client = TestClient(app)


def test_legacy_chat(monkeypatch):
    monkeypatch.setattr(routes, "answer_chat", lambda q, history: "hello")
    assert client.post("/api/chat", data={"question": "hi"}).json() == {"answer": "hello"}
    assert client.get("/").status_code == 200


def test_legacy_document_endpoints(monkeypatch):
    async def fake(doc, question, history):
        return "answer", ["passage"]
    monkeypatch.setattr(routes, "answer_with_rag_doc", fake)
    for path, field in (("/api/doc/ask", "doc"), ("/api/pdf/ask", "pdf")):
        response = client.post(path, data={"question": "hi"}, files={field: ("test.txt", b"abc")})
        assert response.json() == {"answer": "answer", "sources": ["passage"]}


def test_legacy_url(monkeypatch):
    async def fake(url, question, history):
        return "answer", ["passage"]
    monkeypatch.setattr(routes, "answer_with_rag_url", fake)
    assert client.post("/api/url/ask", data={"url": "https://example.com", "question": "hi"}).json() == {
        "answer": "answer", "sources": ["passage"]}


def test_history_filters_and_provider_error(monkeypatch):
    assert routes._parse_history('[null, {"role":"system","content":"bad"},{"role":"user","content":"ok"}]') == [
        {"role":"user","content":"ok"}]
    def bad(*args, **kwargs):
        raise RuntimeError("private-key-or-details")
    monkeypatch.setattr(routes, "answer_chat", bad)
    response = client.post("/api/chat", data={"question": "hi"})
    assert response.status_code == 502
    assert "private-key" not in response.text


@pytest.mark.parametrize("url", ["http://127.0.0.1", "https://[::1]", "http://169.254.169.254",
                                 "ftp://example.com", "http://user:pass@example.com", "http://example.com:8080"])
def test_block_unsafe_destinations(url):
    with pytest.raises(ValueError):
        asyncio.run(url_service.resolve_public_url(url))


def test_upload_limit(monkeypatch):
    from starlette.datastructures import UploadFile
    monkeypatch.setattr(rag_service, "MAX_UPLOAD", 3)
    with pytest.raises(ValueError):
        asyncio.run(rag_service.read_upload(UploadFile(io.BytesIO(b"abcd"))))


def test_content_addressed_faiss(monkeypatch, tmp_path):
    service = vector_service.vector_service_singleton
    monkeypatch.setattr(service, "settings", SimpleNamespace(faiss_index_dir=str(tmp_path)))
    monkeypatch.setattr(service.embedder, "embed_texts",
                         lambda texts: np.array([[1, 0] for _ in texts], dtype=np.float32))
    contexts, citations = rag_service.retrieve_context("first text", "question", "same URL")
    assert contexts == ["[1] first text"]
    assert citations[0]["source"] == "same URL"
    contexts, _ = rag_service.retrieve_context("changed text", "question", "same URL")
    assert contexts == ["[1] changed text"]
    assert len(list(tmp_path.glob("*.index"))) == 2


def test_agent_native_tool_loop(monkeypatch):
    from app.agents import graph
    monkeypatch.setattr(graph, "retrieve_context", lambda *args: (["[1] evidence"], [{"source": "sample", "text": "evidence", "passage": 1}]))
    call = protos.Part(function_call=protos.FunctionCall(name="search_attachment", args={"query":"find"}))
    response = SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[call]))])
    final = SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[protos.Part(text="answer")]))],
                            text="answer")
    class Chat:
        def __init__(self):
            self.messages = []
        def send_message(self, message, **kwargs):
            self.messages.append(message)
            return response if len(self.messages) == 1 else final
    chat = Chat()
    model = SimpleNamespace(start_chat=lambda **kwargs: chat)
    result = graph.make_graph("text", model=model).invoke(
        {"question": "find", "observations": [], "calls": 0, "done": False, "answer": "", "citations": []})
    assert result["answer"] == "answer"
    assert result["calls"] == 1
    assert result["citations"] == [{"source": "sample", "text": "evidence", "passage": 1}]
    assert chat.messages[1][0].function_response.name == "search_attachment"


def test_agent_tool_limit(monkeypatch):
    from app.agents import graph
    monkeypatch.setattr(graph, "retrieve_context", lambda *args: (["evidence"], []))
    call = protos.Part(function_call=protos.FunctionCall(name="search_attachment", args={"query":"find"}))
    response = SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[call]))])
    model = SimpleNamespace(start_chat=lambda **kwargs: SimpleNamespace(send_message=lambda *a, **k: response))
    result = graph.make_graph("text", model=model).invoke(
        {"question": "find", "observations": [], "calls": 0, "done": False, "answer": "", "citations": []},
        config={"recursion_limit": 10})
    assert result["calls"] == graph.MAX_TOOL_CALLS
    assert "limit" in result["answer"]


def test_image_validation():
    from PIL import Image
    raw = io.BytesIO()
    Image.new("RGB", (2, 2)).save(raw, format="PNG")
    assert agent_routes.decode_image(raw.getvalue()).size == (2, 2)
    with pytest.raises(OSError):
        agent_routes.decode_image(b"not an image")


def test_automation_requires_auth_and_approval(monkeypatch):
    monkeypatch.setenv("ASKFLOW_AUTOMATION_TOKEN", "test-token")
    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://localhost:5678/webhook/test")
    data = {"title": "Test", "description": "Test", "approved": False}
    assert client.post("/api/automation/ticket", json=data).status_code == 401
    assert client.post("/api/automation/ticket", json=data, headers={"Authorization":"Bearer test-token"}).status_code == 403


def test_agent_api_image(monkeypatch):
    from app.agents import graph
    from PIL import Image
    raw = io.BytesIO()
    Image.new("RGB", (2, 2)).save(raw, format="PNG")
    def fake(question, text, source, image):
        assert image.size == (2, 2)
        return {"answer": "image", "tools_used": ["inspect_image"], "citations": []}
    monkeypatch.setattr(graph, "run_agent", fake)
    response = client.post("/api/agent", data={"question":"what"}, files={"image": ("test.png",raw.getvalue())})
    assert response.json()["answer"] == "image"


def test_automation_delivery_mock(monkeypatch):
    import httpx
    monkeypatch.setenv("ASKFLOW_AUTOMATION_TOKEN", "test-token")
    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://localhost:5678/webhook/test")
    original = httpx.AsyncClient
    sent = []
    def handler(request):
        sent.append(request)
        return httpx.Response(200, json={"ok": True})
    monkeypatch.setattr(agent_routes.httpx, "AsyncClient", lambda **kwargs: original(
        transport=httpx.MockTransport(handler), **kwargs))
    response = client.post("/api/automation/ticket", json={"title":"Test","description":"Test","approved":True},
                           headers={"Authorization":"Bearer test-token"})
    assert response.json() == {"status":"submitted"}
    assert len(sent) == 1


def test_redirect_revalidated(monkeypatch):
    import httpx
    original = httpx.AsyncClient
    requested = []
    def handler(request):
        requested.append(request)
        return httpx.Response(302, headers={"Location":"http://127.0.0.1/"})
    actual_resolve = url_service.resolve_public_url
    async def resolve(url):
        if "example.com" in url:
            return httpx.URL(url), "93.184.216.34"
        return await actual_resolve(url)
    monkeypatch.setattr(url_service, "resolve_public_url", resolve)
    monkeypatch.setattr(url_service.httpx, "AsyncClient", lambda **kwargs: original(
        transport=httpx.MockTransport(handler), **kwargs))
    with pytest.raises(ValueError, match="non-public"):
        asyncio.run(url_service.extract_url_text("https://example.com"))
    assert len(requested) == 1
    assert requested[0].url.host == "93.184.216.34"
    assert requested[0].headers["Host"] == "example.com"
