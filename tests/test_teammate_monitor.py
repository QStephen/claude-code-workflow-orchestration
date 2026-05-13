"""Tests for teammate_monitor.py SubagentStop hook."""

import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, "hooks/SubagentStop")
from teammate_monitor import (
    check_stalled_teammates,
    load_heartbeats,
    save_heartbeats,
    update_heartbeat,
)


def test_load_heartbeats_empty():
    """No file exists -> default structure with empty teammates."""
    with tempfile.TemporaryDirectory() as tmp:
        state_dir = Path(tmp)
        result = load_heartbeats(state_dir)
        assert result["teammates"] == {}
        assert "timeout_threshold_seconds" in result


def test_update_heartbeat():
    """New teammate -> status='active', task_count=1."""
    heartbeats = {"teammates": {}, "timeout_threshold_seconds": 300}
    update_heartbeat(heartbeats, "code-reviewer")

    entry = heartbeats["teammates"]["code-reviewer"]
    assert entry["status"] == "active"
    assert entry["task_count"] == 1
    assert "registered_at" in entry
    assert "last_activity" in entry


def test_update_heartbeat_increments_count():
    """Second update -> task_count=2."""
    heartbeats = {"teammates": {}, "timeout_threshold_seconds": 300}
    update_heartbeat(heartbeats, "code-reviewer")
    update_heartbeat(heartbeats, "code-reviewer")

    entry = heartbeats["teammates"]["code-reviewer"]
    assert entry["task_count"] == 2
    assert entry["status"] == "active"


def test_check_stalled_finds_timeout():
    """Teammate with old last_activity (600s ago, threshold 300s) -> detected as stalled."""
    old_time = (datetime.now(timezone.utc) - timedelta(seconds=600)).isoformat()
    heartbeats = {
        "teammates": {
            "slow-agent": {
                "registered_at": old_time,
                "last_activity": old_time,
                "status": "active",
                "task_count": 1,
            }
        },
        "timeout_threshold_seconds": 300,
    }

    stalled = check_stalled_teammates(heartbeats)
    assert "slow-agent" in stalled
    assert heartbeats["teammates"]["slow-agent"]["status"] == "stalled"


def test_check_stalled_ignores_active():
    """Teammate with recent activity (10s ago) -> not stalled."""
    recent_time = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
    heartbeats = {
        "teammates": {
            "fast-agent": {
                "registered_at": recent_time,
                "last_activity": recent_time,
                "status": "active",
                "task_count": 3,
            }
        },
        "timeout_threshold_seconds": 300,
    }

    stalled = check_stalled_teammates(heartbeats)
    assert stalled == []
    assert heartbeats["teammates"]["fast-agent"]["status"] == "active"


def test_save_and_reload():
    """Save then load -> data preserved."""
    with tempfile.TemporaryDirectory() as tmp:
        state_dir = Path(tmp)
        original = {
            "teammates": {
                "test-agent": {
                    "registered_at": "2026-01-01T00:00:00+00:00",
                    "last_activity": "2026-01-01T01:00:00+00:00",
                    "status": "active",
                    "task_count": 5,
                }
            },
            "timeout_threshold_seconds": 600,
        }

        save_heartbeats(state_dir, original)
        loaded = load_heartbeats(state_dir)

        assert loaded == original
