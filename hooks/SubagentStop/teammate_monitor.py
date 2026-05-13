#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# ///
"""
SubagentStop Hook: Teammate Health Monitoring + Auto-Recovery

Monitors Agent Teams teammate health by tracking heartbeats and detecting
stalled teammates. Only active when team_mode_active state file exists.

Configurable via CLAUDE_TEAMMATE_TIMEOUT env var (default 300 seconds).
"""

import io
import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Force UTF-8 output on Windows (fixes emoji encoding errors)
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

logger = logging.getLogger(__name__)


def get_state_dir() -> Path:
    """Resolve the state directory path from CLAUDE_PROJECT_DIR."""
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())
    return Path(project_dir) / ".claude" / "state"


def load_heartbeats(state_dir: Path) -> dict:
    """Load heartbeats from teammate_heartbeats.json, return default if missing."""
    heartbeat_file = state_dir / "teammate_heartbeats.json"
    if heartbeat_file.exists():
        try:
            return json.loads(heartbeat_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            logger.warning("Failed to read heartbeat file, using defaults")

    timeout = int(os.environ.get("CLAUDE_TEAMMATE_TIMEOUT", "300"))
    return {
        "teammates": {},
        "timeout_threshold_seconds": timeout,
    }


def save_heartbeats(state_dir: Path, heartbeats: dict) -> None:
    """Write heartbeats to teammate_heartbeats.json."""
    state_dir.mkdir(parents=True, exist_ok=True)
    heartbeat_file = state_dir / "teammate_heartbeats.json"
    heartbeat_file.write_text(json.dumps(heartbeats, indent=2) + "\n", encoding="utf-8")


def update_heartbeat(heartbeats: dict, agent_name: str) -> None:
    """Create or update a teammate entry with active status and incremented task_count."""
    now = datetime.now(timezone.utc).isoformat()
    teammates = heartbeats.setdefault("teammates", {})

    if agent_name in teammates:
        teammates[agent_name]["last_activity"] = now
        teammates[agent_name]["status"] = "active"
        teammates[agent_name]["task_count"] += 1
    else:
        teammates[agent_name] = {
            "registered_at": now,
            "last_activity": now,
            "status": "active",
            "task_count": 1,
        }


def check_stalled_teammates(heartbeats: dict) -> list[str]:
    """Check all teammates against timeout threshold, mark stalled ones.

    Returns list of stalled teammate names.
    """
    timeout = heartbeats.get("timeout_threshold_seconds", 300)
    now = datetime.now(timezone.utc)
    stalled: list[str] = []

    for name, info in heartbeats.get("teammates", {}).items():
        if info.get("status") == "stalled":
            stalled.append(name)
            continue

        last_activity_str = info.get("last_activity")
        if not last_activity_str:
            continue

        last_activity = datetime.fromisoformat(last_activity_str)
        elapsed = (now - last_activity).total_seconds()

        if elapsed > timeout:
            info["status"] = "stalled"
            stalled.append(name)

    return stalled


def main() -> int:
    """Main entry point."""
    state_dir = get_state_dir()

    # Only run in Team Mode
    if not (state_dir / "team_mode_active").exists():
        return 0

    # Get subagent info from environment
    subagent_type = os.environ.get("SUBAGENT_TYPE", "unknown")
    subagent_status = os.environ.get("SUBAGENT_STATUS", "unknown")

    # Load heartbeats
    heartbeats = load_heartbeats(state_dir)

    # Update heartbeat on successful completion
    if subagent_status == "completed":
        update_heartbeat(heartbeats, subagent_type)

    # Check for stalled teammates
    stalled = check_stalled_teammates(heartbeats)

    if stalled:
        stalled_list = ", ".join(stalled)
        print("")  # noqa: T201
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")  # noqa: T201
        print("WARNING: Stalled teammates detected")  # noqa: T201
        print(f"   Stalled: {stalled_list}")  # noqa: T201
        print(f"   Timeout: {heartbeats.get('timeout_threshold_seconds', 300)}s")  # noqa: T201
        print("   Action: Consider sending a message or restarting stalled agents")  # noqa: T201
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")  # noqa: T201
        print("")  # noqa: T201

    # Save updated heartbeats
    save_heartbeats(state_dir, heartbeats)

    return 0


if __name__ == "__main__":
    sys.exit(main())
