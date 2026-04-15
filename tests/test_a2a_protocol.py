"""Tests for the A2A (Agent-to-Agent) protocol utilities."""
import json
import pytest
from shared.a2a_protocol import (
    A2AMessage,
    A2ARequest,
    A2AResponse,
    A2AProtocol,
    MessageRole,
    PartKind,
)


class TestA2AMessage:
    def test_create_default(self):
        msg = A2AMessage()
        assert msg.message_id.startswith("msg-")
        assert msg.context_id == "default"
        assert msg.role == MessageRole.USER
        assert msg.parts == []

    def test_create_with_values(self):
        msg = A2AMessage(
            message_id="test-1",
            context_id="ctx-1",
            role=MessageRole.ASSISTANT,
        )
        assert msg.message_id == "test-1"
        assert msg.context_id == "ctx-1"
        assert msg.role == MessageRole.ASSISTANT

    def test_add_text_part(self):
        msg = A2AMessage().add_text_part("hello")
        assert len(msg.parts) == 1
        assert msg.parts[0]["kind"] == "text"
        assert msg.parts[0]["text"] == "hello"

    def test_add_code_part(self):
        msg = A2AMessage().add_code_part("print(1)", "python")
        assert msg.parts[0]["kind"] == "code"
        assert msg.parts[0]["code"] == "print(1)"
        assert msg.parts[0]["language"] == "python"

    def test_add_data_part(self):
        msg = A2AMessage().add_data_part({"key": "val"})
        assert msg.parts[0]["kind"] == "data"
        assert msg.parts[0]["data"] == {"key": "val"}

    def test_chaining(self):
        msg = (
            A2AMessage()
            .add_text_part("hello")
            .add_code_part("x=1")
            .add_data_part({"a": 1})
        )
        assert len(msg.parts) == 3

    def test_to_dict(self):
        msg = A2AMessage(message_id="m1", context_id="c1")
        d = msg.to_dict()
        assert d["messageId"] == "m1"
        assert d["contextId"] == "c1"
        assert d["role"] == "user"
        assert "timestamp" in d

    def test_from_dict_roundtrip(self):
        original = A2AMessage(
            message_id="m1",
            context_id="c1",
            role=MessageRole.ASSISTANT,
        ).add_text_part("hi")
        d = original.to_dict()
        restored = A2AMessage.from_dict(d)
        assert restored.message_id == "m1"
        assert restored.context_id == "c1"
        assert restored.role == MessageRole.ASSISTANT
        assert len(restored.parts) == 1


class TestA2ARequest:
    def test_create(self):
        msg = A2AMessage().add_text_part("test")
        req = A2ARequest(method="tasks/send", message=msg)
        assert req.jsonrpc == "2.0"
        assert req.method == "tasks/send"
        assert req.request_id.startswith("req-")
        assert "message" in req.params

    def test_to_dict(self):
        msg = A2AMessage().add_text_part("test")
        req = A2ARequest(method="tasks/send", message=msg, request_id="r1")
        d = req.to_dict()
        assert d["jsonrpc"] == "2.0"
        assert d["method"] == "tasks/send"
        assert d["id"] == "r1"
        assert "params" in d
        assert "message" in d["params"]

    def test_to_json(self):
        msg = A2AMessage().add_text_part("test")
        req = A2ARequest(method="tasks/send", message=msg)
        j = req.to_json()
        parsed = json.loads(j)
        assert parsed["method"] == "tasks/send"

    def test_from_dict_roundtrip(self):
        msg = A2AMessage(context_id="c1").add_text_part("hello")
        req = A2ARequest(method="tasks/send", message=msg, request_id="r1")
        d = req.to_dict()
        restored = A2ARequest.from_dict(d)
        assert restored.method == "tasks/send"
        assert restored.request_id == "r1"
        # The message should be in params after from_dict
        msg_dict = restored.params.get("message")
        assert msg_dict is not None or any(
            "message" in str(v) for v in restored.params.values()
        )


class TestA2AResponse:
    def test_success(self):
        resp = A2AResponse.success("r1", {"code": "print(1)"})
        assert resp.result == {"code": "print(1)"}
        assert resp.error is None

    def test_error(self):
        resp = A2AResponse.error("r1", -32000, "fail")
        assert resp.error["code"] == -32000
        assert resp.error["message"] == "fail"
        assert resp.result is None

    def test_to_dict_success(self):
        resp = A2AResponse.success("r1", "ok")
        d = resp.to_dict()
        assert d["jsonrpc"] == "2.0"
        assert d["id"] == "r1"
        assert d["result"] == "ok"
        assert "error" not in d

    def test_to_dict_error(self):
        resp = A2AResponse.error("r1", -1, "bad")
        d = resp.to_dict()
        assert "error" in d
        assert "result" not in d

    def test_from_dict_success(self):
        d = {"id": "r1", "jsonrpc": "2.0", "result": {"approved": True}}
        resp = A2AResponse.from_dict(d)
        assert resp.result == {"approved": True}
        assert resp.error is None

    def test_from_dict_error(self):
        d = {"id": "r1", "jsonrpc": "2.0", "error": {"code": -1, "message": "err"}}
        resp = A2AResponse.from_dict(d)
        assert resp.error is not None
        assert resp.result is None


class TestA2AProtocol:
    def test_create_task_message(self):
        req = A2AProtocol.create_task_message("hello", context_id="c1")
        assert req.method == "tasks/send"
        d = req.to_dict()
        msg = d["params"]["message"]
        assert msg["contextId"] == "c1"
        assert any(p["text"] == "hello" for p in msg["parts"])

    def test_create_code_generation_request(self):
        tools = [{"name": "get_users", "description": "Get users"}]
        req = A2AProtocol.create_code_generation_request(tools, iteration=1)
        d = req.to_dict()
        msg = d["params"]["message"]
        assert msg["metadata"]["task"] == "generate_code"
        assert msg["metadata"]["iteration"] == 1

    def test_create_code_generation_with_feedback(self):
        tools = [{"name": "t1", "description": "d1"}]
        feedback = {"quality_score": 50, "errors": [{"message": "bad"}]}
        req = A2AProtocol.create_code_generation_request(
            tools, iteration=2, feedback=feedback
        )
        d = req.to_dict()
        msg = d["params"]["message"]
        assert msg["metadata"]["has_feedback"] is True

    def test_create_validation_request(self):
        code = "from fastmcp import FastMCP\nmcp = FastMCP('test')"
        req = A2AProtocol.create_validation_request(code, iteration=1)
        d = req.to_dict()
        msg = d["params"]["message"]
        assert msg["metadata"]["task"] == "validate_code"
        # Code should be in a code part
        assert any(p.get("kind") == "code" for p in msg["parts"])

    def test_parse_validation_response_success(self):
        resp = A2AResponse.success("r1", {"approved": True, "quality_score": 90})
        result = A2AProtocol.parse_validation_response(resp)
        assert result["approved"] is True
        assert result["quality_score"] == 90

    def test_parse_validation_response_error(self):
        resp = A2AResponse.error("r1", -1, "fail")
        result = A2AProtocol.parse_validation_response(resp)
        assert result["approved"] is False

    def test_parse_generated_code_from_result(self):
        resp = A2AResponse.success("r1", {"code": "print(1)"})
        code = A2AProtocol.parse_generated_code(resp)
        assert code == "print(1)"

    def test_parse_generated_code_error(self):
        resp = A2AResponse.error("r1", -1, "fail")
        code = A2AProtocol.parse_generated_code(resp)
        assert code is None
