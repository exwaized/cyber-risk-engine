"""
tests/test_supervisor_agent.py
Tests for supervisor routing, retry, escalation, and loop-guard logic.
OpenAI client is mocked via AsyncMock — no API calls made during test runs.
"""
from __future__ import annotations
import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch

from agents.supervisor_agent import (
    supervisor_agent,
    _validate_output,
    DEFAULT_SPECIALISTS,
    MAX_ITERATIONS,
    MAX_RETRIES_PER_SPECIALIST,
    BLAST_RADIUS_ESCALATION_THRESHOLD,
)
from agents.state import AgentState


# ── Fixtures ─────────────────────────────────────────────────────────────────

def _base_state(**overrides) -> AgentState:
    """
    Minimal valid AgentState for supervisor tests.
    Mirrors initial_state in run_propagation_workflow — all control plane fields zeroed.
    """
    state: AgentState = {
        # Input
        "query": "ransomware attack on vendor acme. full assessment.",
        "affected_vendor_id": "acme",
        "attack_type": "ransomware",
        "financial_assumptions": {},
        # Specialist outputs — all empty at start
        "retrieved_docs": [],
        "graph_context": {},
        "propagation_chain": [],
        "blast_radius": 0,
        "risk_scores": {},
        "financial_breakdown": None,
        "coverage_analysis": None,
        "executive_report": None,
        "errors": [],
        # Supervisor control plane
        "needed_specialists": [],
        "completed_specialists": [],
        "confidence_scores": {},
        "retry_counts": {},
        "iteration": 0,
        "requires_human_review": False,
        "supervisor_reasoning": "",
        "next_node": "",
    }
    state.update(overrides)
    return state


def _mock_openai_response(specialists: list[str]) -> AsyncMock:
    """
    Builds an AsyncMock that mimics _client.chat.completions.create
    returning a JSON-mode response with the given specialist list.
    """
    mock_message = MagicMock()
    mock_message.content = json.dumps({"specialists": specialists})

    mock_choice = MagicMock()
    mock_choice.message = mock_message

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]

    mock_create = AsyncMock(return_value=mock_response)
    return mock_create


# ── Category 1: Routing logic ─────────────────────────────────────────────────

class TestSupervisorRouting:

    @pytest.mark.asyncio
    async def test_iteration_0_initialises_control_plane(self):
        """
        On first entry (iteration=0), supervisor must initialise all control
        plane fields and route to the first specialist in the plan.
        """
        with patch(
            "agents.supervisor_agent._client") as mock_client:
            mock_client.chat.completions.create = _mock_openai_response(DEFAULT_SPECIALISTS)

            result = await supervisor_agent(_base_state())

        assert result["needed_specialists"] == DEFAULT_SPECIALISTS
        assert result["completed_specialists"] == []
        assert result["iteration"] == 0
        assert result["next_node"] == DEFAULT_SPECIALISTS[0]

    @pytest.mark.asyncio
    async def test_focused_query_skips_unnecessary_specialists(self):
        """
        Supervisor should invoke only specialists the LLM classifier returns —
        not always the full default pipeline.
        This is the core dynamic routing proof point vs a fixed sequential chain.
        """
        focused_plan = ["retrieve_documents", "propagate_dependencies"]

        with patch("agents.supervisor_agent._client") as mock_client:
            mock_client.chat.completions.create = _mock_openai_response(focused_plan)

            result = await supervisor_agent(_base_state(
                query="blast radius only — which vendors are affected?"
            ))

        assert result["needed_specialists"] == focused_plan
        assert result["next_node"] == "retrieve_documents"

    @pytest.mark.asyncio
    async def test_routes_to_next_pending_specialist(self):
        state = _base_state(
        iteration=1,
        needed_specialists=DEFAULT_SPECIALISTS,
        completed_specialists=["retrieve_documents"],
        retrieved_docs=[{"chunk": "valid doc"}],  # ADD — validation requires non-empty
    )

        result = await supervisor_agent(state)

        assert result["next_node"] == "propagate_dependencies"

    @pytest.mark.asyncio
    async def test_routes_to_finalize_when_all_complete(self):
        state = _base_state(
        iteration=1,
        needed_specialists=DEFAULT_SPECIALISTS,
        completed_specialists=DEFAULT_SPECIALISTS,
        # ADD — every specialist's validation field must be non-empty
        retrieved_docs=[{"chunk": "doc"}],
        propagation_chain=[{"vendor": "x"}],
        blast_radius=5,
        risk_scores={"acme": {"score": 0.8}},
        financial_breakdown={"total": 1000},
        coverage_analysis={"covered": True},
        executive_report={"summary": "done"},
    )

        result = await supervisor_agent(state)

        assert result["next_node"] == "finalize"

    @pytest.mark.asyncio
    async def test_classifier_failure_falls_back_to_default_pipeline(self):
        """
        If the OpenAI classifier call throws, supervisor must gracefully degrade
        to DEFAULT_SPECIALISTS — never hard-fail on classifier error.
        """
        with patch("agents.supervisor_agent._client") as mock_client:
            mock_client.chat.completions.create = AsyncMock(
                side_effect=Exception("OpenAI timeout")
            )

            result = await supervisor_agent(_base_state())

        # Graceful degradation — full pipeline, no exception raised
        assert result["needed_specialists"] == DEFAULT_SPECIALISTS
        assert result["next_node"] == DEFAULT_SPECIALISTS[0]


# ── Category 2: Retry + validation logic ──────────────────────────────────────

class TestSupervisorRetry:

    @pytest.mark.asyncio
    async def test_retries_specialist_on_invalid_output(self):
        """
        If last specialist wrote empty output (failed _validate_output),
        supervisor must pop it from completed and re-route to it.
        """
        state = _base_state(
            iteration=1,
            needed_specialists=DEFAULT_SPECIALISTS,
            # retrieve_documents listed as completed but retrieved_docs is empty — invalid
            completed_specialists=["retrieve_documents"],
            retrieved_docs=[],   # validation will fail
            retry_counts={},
        )

        result = await supervisor_agent(state)

        assert result["next_node"] == "retrieve_documents"
        assert result["retry_counts"]["retrieve_documents"] == 1
        # Popped from completed since output was invalid
        assert "retrieve_documents" not in result["completed_specialists"]

    @pytest.mark.asyncio
    async def test_stops_retrying_after_cap_and_logs_error(self):
        """
        After MAX_RETRIES_PER_SPECIALIST retries, supervisor must stop retrying,
        append to errors, and move to the next pending specialist.
        """
        state = _base_state(
            iteration=1,
            needed_specialists=DEFAULT_SPECIALISTS,
            completed_specialists=["retrieve_documents"],
            retrieved_docs=[],   # still invalid — retries exhausted
            retry_counts={"retrieve_documents": MAX_RETRIES_PER_SPECIALIST},
        )

        result = await supervisor_agent(state)

        # Should not retry again — move to next specialist
        assert result["next_node"] != "retrieve_documents"
        # Error must be logged
        assert any("retrieve_documents" in e for e in result["errors"])

    @pytest.mark.asyncio
    async def test_accepts_valid_output_and_advances(self):
        """
        If last specialist wrote valid output, supervisor must not retry —
        advance to next pending specialist immediately.
        """
        state = _base_state(
            iteration=1,
            needed_specialists=DEFAULT_SPECIALISTS,
            completed_specialists=["retrieve_documents"],
            retrieved_docs=[{"chunk": "valid doc"}],   # passes validation
        )

        result = await supervisor_agent(state)

        # Valid output — move forward, no retry
        assert result["next_node"] == "propagate_dependencies"
        assert result["retry_counts"].get("retrieve_documents", 0) == 0


# ── Category 3: Escalation + loop guard ───────────────────────────────────────

class TestSupervisorEscalation:

    @pytest.mark.asyncio
    async def test_escalates_to_human_review_on_high_blast_radius(self):
        """
        blast_radius > BLAST_RADIUS_ESCALATION_THRESHOLD must route to
        human_review — not continue to next specialist.
        This is the human-in-loop interrupt proof point.
        """
        state = _base_state(
            iteration=1,
            needed_specialists=DEFAULT_SPECIALISTS,
            completed_specialists=["retrieve_documents", "propagate_dependencies"],
            retrieved_docs=[{"chunk": "doc"}],
            propagation_chain=[{"vendor": "x"}],
            blast_radius=BLAST_RADIUS_ESCALATION_THRESHOLD + 1,  # just over threshold
            requires_human_review=False,
        )

        result = await supervisor_agent(state)

        assert result["next_node"] == "human_review"
        assert result["requires_human_review"] is True

    @pytest.mark.asyncio
    async def test_does_not_re_escalate_if_already_flagged(self):
        """
        After analyst clears the human_review flag, supervisor must not
        re-escalate on the same blast_radius value — avoid infinite escalation loop.
        """
        state = _base_state(
            iteration=2,
            needed_specialists=DEFAULT_SPECIALISTS,
            completed_specialists=["retrieve_documents", "propagate_dependencies"],
            retrieved_docs=[{"chunk": "doc"}],
            propagation_chain=[{"vendor": "x"}],
            blast_radius=BLAST_RADIUS_ESCALATION_THRESHOLD + 1,
            requires_human_review=True,   # already flagged — don't re-escalate
        )

        result = await supervisor_agent(state)

        # Must continue to next specialist, not human_review again
        assert result["next_node"] != "human_review"

    @pytest.mark.asyncio
    async def test_loop_guard_forces_finalize(self):
        """
        iteration > MAX_ITERATIONS must force next_node = 'finalize'.
        Without this, a misbehaving specialist can cause infinite supervisor ping-pong.
        """
        state = _base_state(
            iteration=MAX_ITERATIONS,   # will be incremented to MAX_ITERATIONS + 1 inside node
            needed_specialists=DEFAULT_SPECIALISTS,
            completed_specialists=[],
        )

        result = await supervisor_agent(state)

        assert result["next_node"] == "finalize"
        assert "loop guard" in result["supervisor_reasoning"].lower()


# ── Category 4: _validate_output unit tests ───────────────────────────────────

class TestValidateOutput:
    """
    Unit tests for the validation function directly.
    Faster than full supervisor tests — no async, no mocking needed.
    """

    def test_retrieve_valid(self):
        state = _base_state(retrieved_docs=[{"chunk": "doc"}])
        is_valid, confidence = _validate_output("retrieve_documents", state)
        assert is_valid is True
        assert confidence == 1.0

    def test_retrieve_invalid_empty_list(self):
        state = _base_state(retrieved_docs=[])
        is_valid, _ = _validate_output("retrieve_documents", state)
        assert is_valid is False

    def test_propagation_valid(self):
        state = _base_state(propagation_chain=[{"vendor": "x"}], blast_radius=5)
        is_valid, _ = _validate_output("propagate_dependencies", state)
        assert is_valid is True

    def test_propagation_invalid_zero_blast_radius(self):
        # propagation_chain non-empty but blast_radius still 0 — specialist didn't fully complete
        state = _base_state(propagation_chain=[{"vendor": "x"}], blast_radius=0)
        is_valid, _ = _validate_output("propagate_dependencies", state)
        assert is_valid is False

    def test_unknown_specialist_passes_validation(self):
        # Unknown specialist must not block pipeline — assume valid
        state = _base_state()
        is_valid, confidence = _validate_output("nonexistent_agent", state)
        assert is_valid is True
        assert confidence == 1.0