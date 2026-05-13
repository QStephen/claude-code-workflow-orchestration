import json
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, "scripts")
from statusline import render_workflow_progress


def _make_state_dir(tmp_path: Path) -> Path:
    """Create a .claude/state directory under tmp_path."""
    state_dir = tmp_path / ".claude" / "state"
    state_dir.mkdir(parents=True)
    return state_dir


def test_no_progress_when_inactive(tmp_path: Path) -> None:
    """No delegation_active file → empty string."""
    state_dir = _make_state_dir(tmp_path)
    result = render_workflow_progress(state_dir)
    assert result == ""


def test_progress_with_active_delegation(tmp_path: Path) -> None:
    """Mock state files with wave 2/3 and 4 agents (1 completed) → non-empty string."""
    state_dir = _make_state_dir(tmp_path)

    # Create delegation_active marker
    (state_dir / "delegation_active").touch()

    # Write active_delegations.json
    delegations = {
        "current_wave": 2,
        "total_waves": 3,
        "agents": {
            "agent-1": {"status": "completed"},
            "agent-2": {"status": "running"},
            "agent-3": {"status": "running"},
            "agent-4": {"status": "pending"},
        },
    }
    (state_dir / "active_delegations.json").write_text(
        json.dumps(delegations), encoding="utf-8"
    )

    # Write active_task_graph.json
    task_graph = {
        "waves": [
            [{"id": "t1"}],
            [{"id": "t2"}, {"id": "t3"}, {"id": "t4"}],
            [{"id": "t5"}],
        ]
    }
    (state_dir / "active_task_graph.json").write_text(
        json.dumps(task_graph), encoding="utf-8"
    )

    result = render_workflow_progress(state_dir)
    assert result != ""
    assert "2" in result
    assert "3" in result


def test_progress_missing_files(tmp_path: Path) -> None:
    """delegation_active exists but no JSON files → empty string."""
    state_dir = _make_state_dir(tmp_path)

    # Create delegation_active marker only — no JSON files
    (state_dir / "delegation_active").touch()

    result = render_workflow_progress(state_dir)
    assert result == ""
