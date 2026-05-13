"""Tests for wave_optimizer."""

import sys

sys.path.insert(0, "scripts")
from wave_optimizer import optimize_waves


def test_no_optimization_needed():
    """Linear chain (A→B→C), all waves correct."""
    plan = {
        "execution_mode": "subagent",
        "phases": [
            {"id": "p1", "title": "A", "wave": 1, "dependencies": []},
            {"id": "p2", "title": "B", "wave": 2, "dependencies": ["p1"]},
            {"id": "p3", "title": "C", "wave": 3, "dependencies": ["p2"]},
        ],
    }
    result = optimize_waves(plan)
    assert result["optimized"] is False
    assert result["waves_before"] == 3
    assert result["waves_after"] == 3
    assert result["changes"] == []


def test_merge_independent_waves():
    """A→{B,C}→D where B and C are in separate waves but both only depend on A."""
    plan = {
        "execution_mode": "subagent",
        "phases": [
            {"id": "p1", "title": "A", "wave": 1, "dependencies": []},
            {"id": "p2", "title": "B", "wave": 2, "dependencies": ["p1"]},
            {"id": "p3", "title": "C", "wave": 3, "dependencies": ["p1"]},
            {"id": "p4", "title": "D", "wave": 4, "dependencies": ["p2", "p3"]},
        ],
    }
    result = optimize_waves(plan)
    assert result["optimized"] is True
    assert result["waves_before"] == 4
    assert result["waves_after"] == 3
    # B and C should both be in wave 2
    optimized_phases = {p["id"]: p for p in result["plan"]["phases"]}
    assert optimized_phases["p2"]["wave"] == 2
    assert optimized_phases["p3"]["wave"] == 2
    assert optimized_phases["p4"]["wave"] == 3


def test_preserves_real_dependencies():
    """Linear chain stays linear."""
    plan = {
        "execution_mode": "subagent",
        "phases": [
            {"id": "p1", "title": "Design", "wave": 1, "dependencies": []},
            {"id": "p2", "title": "Implement", "wave": 2, "dependencies": ["p1"]},
            {"id": "p3", "title": "Test", "wave": 3, "dependencies": ["p2"]},
            {"id": "p4", "title": "Deploy", "wave": 4, "dependencies": ["p3"]},
        ],
    }
    result = optimize_waves(plan)
    assert result["optimized"] is False
    assert result["waves_before"] == 4
    assert result["waves_after"] == 4


def test_single_phase_plan():
    """One phase, nothing to optimize."""
    plan = {
        "execution_mode": "subagent",
        "phases": [
            {"id": "p1", "title": "Only Phase", "wave": 1, "dependencies": []},
        ],
    }
    result = optimize_waves(plan)
    assert result["optimized"] is False
    assert result["waves_before"] == 1
    assert result["waves_after"] == 1


def test_verification_wave_stays_last():
    """Phase with agent task-completion-verifier should be in max wave."""
    plan = {
        "execution_mode": "subagent",
        "phases": [
            {"id": "p1", "title": "A", "wave": 1, "dependencies": []},
            {"id": "p2", "title": "B", "wave": 2, "dependencies": ["p1"]},
            {
                "id": "p3",
                "title": "Verify",
                "wave": 3,
                "dependencies": ["p1"],
                "agent": "task-completion-verifier",
            },
        ],
    }
    result = optimize_waves(plan)
    # Without verification pinning, p3 would be wave 2 (only depends on p1)
    # But verification should stay at max wave (2 in this case)
    optimized_phases = {p["id"]: p for p in result["plan"]["phases"]}
    assert optimized_phases["p3"]["wave"] == 2
    assert optimized_phases["p2"]["wave"] == 2


def test_diff_report_content():
    """Verify changes list contains moved phase info."""
    plan = {
        "execution_mode": "subagent",
        "phases": [
            {"id": "p1", "title": "Setup", "wave": 1, "dependencies": []},
            {"id": "p2", "title": "Frontend", "wave": 3, "dependencies": ["p1"]},
            {"id": "p3", "title": "Backend", "wave": 2, "dependencies": ["p1"]},
        ],
    }
    result = optimize_waves(plan)
    assert result["optimized"] is True
    assert len(result["changes"]) > 0
    # Check that changes mention the phase that moved
    changes_text = " ".join(result["changes"])
    assert "Frontend" in changes_text
    assert "wave 3" in changes_text
    assert "wave 2" in changes_text
