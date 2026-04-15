"""Tests for the Pydantic message type models."""
import pytest
from shared.message_types import (
    PipelineState,
    PipelineContext,
    PipelineConfig,
    ValidationResponse,
    ValidationIssue,
    FixInstruction,
    LLMValidationResult,
    Tool,
    ToolParameter,
    SourceType,
    AgentType,
    UIUpdateType,
    create_tool_from_dict,
    create_pipeline_context,
    create_ui_update,
)


class TestPipelineState:
    def test_all_states_exist(self):
        assert PipelineState.INITIAL == "initial"
        assert PipelineState.DONE == "done"
        assert PipelineState.FAILED_FINAL == "failed_final"

    def test_state_values(self):
        states = [s.value for s in PipelineState]
        assert "initial" in states
        assert "generating_code" in states
        assert "validating_code" in states


class TestPipelineContext:
    def test_create_default(self):
        ctx = PipelineContext()
        assert ctx.state == PipelineState.INITIAL
        assert ctx.iteration == 0
        assert ctx.tools == []
        assert ctx.generated_code is None
        assert ctx.best_score == 0

    def test_update_state(self):
        ctx = PipelineContext()
        ctx.update_state(PipelineState.GENERATING_CODE)
        assert ctx.state == PipelineState.GENERATING_CODE

    def test_golden_code_tracking(self):
        ctx = PipelineContext()
        ctx.best_code = "print(1)"
        ctx.best_score = 85
        ctx.best_iteration = 2
        assert ctx.best_score == 85
        assert ctx.best_iteration == 2

    def test_code_history(self):
        ctx = PipelineContext()
        ctx.code_history.append({"iteration": 1, "score": 50})
        ctx.code_history.append({"iteration": 2, "score": 85})
        assert len(ctx.code_history) == 2


class TestValidationResponse:
    def test_create_approved(self):
        resp = ValidationResponse(approved=True, quality_score=95, iteration=1)
        assert resp.approved is True
        assert resp.quality_score == 95

    def test_create_rejected(self):
        resp = ValidationResponse(
            approved=False,
            quality_score=40,
            iteration=2,
            errors=[
                ValidationIssue(severity="critical", message="Syntax error")
            ],
        )
        assert resp.approved is False
        assert len(resp.errors) == 1

    def test_dict_serialization(self):
        resp = ValidationResponse(
            approved=True,
            quality_score=90,
            warnings=[
                ValidationIssue(severity="warning", message="Missing timeout")
            ],
        )
        d = resp.dict()
        assert d["approved"] is True
        assert d["quality_score"] == 90
        assert len(d["warnings"]) == 1

    def test_fix_instructions_field(self):
        resp = ValidationResponse(
            approved=False,
            quality_score=30,
            fix_instructions=[
                FixInstruction(
                    error_code="E999",
                    message="Syntax error",
                    fix_instruction="Fix the syntax",
                )
            ],
        )
        assert len(resp.fix_instructions) == 1
        assert resp.fix_instructions[0].error_code == "E999"

    def test_regeneration_hints_field(self):
        resp = ValidationResponse(
            approved=False,
            quality_score=50,
            regeneration_hints=["Check indentation", "Add imports"],
        )
        assert len(resp.regeneration_hints) == 2


class TestValidationIssue:
    def test_minimal(self):
        issue = ValidationIssue(severity="error", message="bad code")
        assert issue.severity == "error"
        assert issue.message == "bad code"
        assert issue.line is None

    def test_full(self):
        issue = ValidationIssue(
            severity="critical",
            message="Missing import",
            line=5,
            code="IMPORT_ERROR",
            category="import",
            code_snippet="x = FastMCP()",
            suggestion="Add: from fastmcp import FastMCP",
            points_deducted=20,
            description="Detailed description",
        )
        assert issue.points_deducted == 20
        assert issue.category == "import"


class TestTool:
    def test_create(self):
        tool = Tool(name="get_user", description="Get user")
        assert tool.name == "get_user"
        assert tool.parameters == []

    def test_with_parameters(self):
        tool = Tool(
            name="get_user",
            description="Get user",
            method="GET",
            path="/users/{id}",
            parameters=[
                ToolParameter(name="id", type="integer", required=True),
            ],
        )
        assert len(tool.parameters) == 1
        assert tool.parameters[0].required is True

    def test_create_from_dict(self):
        d = {
            "name": "search",
            "description": "Search items",
            "method": "GET",
            "path": "/search",
            "parameters": [
                {"name": "q", "type": "string", "required": True}
            ],
        }
        tool = create_tool_from_dict(d)
        assert tool.name == "search"
        assert len(tool.parameters) == 1


class TestUtilityFunctions:
    def test_create_pipeline_context(self):
        ctx = create_pipeline_context("my-ctx")
        assert ctx.context_id == "my-ctx"
        assert ctx.state == PipelineState.INITIAL

    def test_create_ui_update(self):
        update = create_ui_update(
            UIUpdateType.STATE_CHANGE,
            "ctx-1",
            {"from_state": "initial", "to_state": "generating_code"},
        )
        assert update.update_type == UIUpdateType.STATE_CHANGE
        assert update.context_id == "ctx-1"


class TestEnums:
    def test_source_types(self):
        assert SourceType.FILE == "file"
        assert SourceType.URL == "url"
        assert SourceType.SDK == "sdk"

    def test_agent_types(self):
        assert AgentType.ORCHESTRATOR == "orchestrator"
        assert AgentType.GENERATOR == "generator"
        assert AgentType.VALIDATOR == "validator"
        assert AgentType.UI_CONTROLLER == "ui_controller"
