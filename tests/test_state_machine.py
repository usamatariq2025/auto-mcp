"""Tests for the pipeline state machine."""
import asyncio
import pytest
from agents.orchestrator.state_machine import PipelineStateMachine
from shared.message_types import PipelineState, PipelineConfig, ValidationResponse


@pytest.fixture
def sm():
    return PipelineStateMachine(PipelineConfig(max_iterations=5))


@pytest.fixture
def ctx(sm):
    return sm.create_context()


class TestContextCreation:
    def test_create_context(self, sm):
        ctx = sm.create_context()
        assert ctx.state == PipelineState.INITIAL
        assert ctx.iteration == 0
        assert ctx.context_id is not None

    def test_create_context_with_id(self, sm):
        ctx = sm.create_context(context_id="test-123")
        assert ctx.context_id == "test-123"

    def test_get_context(self, sm, ctx):
        found = sm.get_context(ctx.context_id)
        assert found is ctx

    def test_get_nonexistent_context(self, sm):
        assert sm.get_context("nonexistent") is None


class TestTransitions:
    @pytest.mark.asyncio
    async def test_initial_to_input_received(self, sm, ctx):
        ok = await sm.transition(ctx.context_id, PipelineState.INPUT_RECEIVED)
        assert ok is True
        assert ctx.state == PipelineState.INPUT_RECEIVED

    @pytest.mark.asyncio
    async def test_invalid_transition_rejected(self, sm, ctx):
        # Can't go from INITIAL directly to GENERATING_CODE
        ok = await sm.transition(ctx.context_id, PipelineState.GENERATING_CODE)
        assert ok is False
        assert ctx.state == PipelineState.INITIAL

    @pytest.mark.asyncio
    async def test_full_success_path(self, sm, ctx):
        transitions = [
            PipelineState.INPUT_RECEIVED,
            PipelineState.COLLECTING_TOOLS,
            PipelineState.TOOLS_READY,
            PipelineState.GENERATING_CODE,
            PipelineState.AWAITING_VALIDATION,
            PipelineState.VALIDATING_CODE,
            PipelineState.VALIDATION_RESULT,
        ]
        for state in transitions:
            ok = await sm.transition(ctx.context_id, state)
            assert ok is True, f"Failed transition to {state}"

        # Set approved validation result, then transition to DONE
        ctx.validation_result = ValidationResponse(approved=True, quality_score=90)
        ok = await sm.transition(ctx.context_id, PipelineState.DONE)
        assert ok is True
        assert ctx.state == PipelineState.DONE

    @pytest.mark.asyncio
    async def test_rejection_to_regen(self, sm, ctx):
        """Test the rejection -> regeneration path."""
        for state in [
            PipelineState.INPUT_RECEIVED,
            PipelineState.COLLECTING_TOOLS,
            PipelineState.TOOLS_READY,
            PipelineState.GENERATING_CODE,
            PipelineState.AWAITING_VALIDATION,
            PipelineState.VALIDATING_CODE,
            PipelineState.VALIDATION_RESULT,
        ]:
            await sm.transition(ctx.context_id, state)

        # Set rejected with iterations remaining
        ctx.validation_result = ValidationResponse(approved=False, quality_score=40)
        ctx.iteration = 1  # Less than max

        ok = await sm.transition(ctx.context_id, PipelineState.AWAITING_REGEN)
        assert ok is True

    @pytest.mark.asyncio
    async def test_max_iterations_leads_to_failed(self, sm, ctx):
        for state in [
            PipelineState.INPUT_RECEIVED,
            PipelineState.COLLECTING_TOOLS,
            PipelineState.TOOLS_READY,
            PipelineState.GENERATING_CODE,
            PipelineState.AWAITING_VALIDATION,
            PipelineState.VALIDATING_CODE,
            PipelineState.VALIDATION_RESULT,
        ]:
            await sm.transition(ctx.context_id, state)

        ctx.validation_result = ValidationResponse(approved=False, quality_score=30)
        ctx.iteration = 5  # At max

        ok = await sm.transition(ctx.context_id, PipelineState.FAILED_FINAL)
        assert ok is True
        assert ctx.state == PipelineState.FAILED_FINAL

    @pytest.mark.asyncio
    async def test_nonexistent_context_fails(self, sm):
        ok = await sm.transition("no-such-ctx", PipelineState.INPUT_RECEIVED)
        assert ok is False


class TestIteration:
    def test_increment_iteration(self, sm, ctx):
        assert ctx.iteration == 0
        new_val = sm.increment_iteration(ctx.context_id)
        assert new_val == 1
        assert ctx.iteration == 1

    def test_can_regenerate_within_limit(self, sm, ctx):
        ctx.iteration = 3
        assert sm.can_regenerate(ctx.context_id) is True

    def test_cannot_regenerate_at_max(self, sm, ctx):
        ctx.iteration = 5
        assert sm.can_regenerate(ctx.context_id) is False

    def test_cannot_regenerate_nonexistent(self, sm):
        assert sm.can_regenerate("nope") is False


class TestEventCallbacks:
    @pytest.mark.asyncio
    async def test_state_change_callback(self, sm, ctx):
        events = []

        async def on_change(cid, data):
            events.append((cid, data))

        sm.on_event("state_change", on_change)
        await sm.transition(ctx.context_id, PipelineState.INPUT_RECEIVED)

        assert len(events) == 1
        assert events[0][0] == ctx.context_id
        assert events[0][1]["to_state"] == "input_received"


class TestReset:
    @pytest.mark.asyncio
    async def test_reset_context(self, sm, ctx):
        await sm.transition(ctx.context_id, PipelineState.INPUT_RECEIVED)
        ctx.iteration = 3
        ctx.generated_code = "some code"

        await sm.reset_context(ctx.context_id)

        assert ctx.state == PipelineState.INITIAL
        assert ctx.iteration == 0
        assert ctx.generated_code is None
