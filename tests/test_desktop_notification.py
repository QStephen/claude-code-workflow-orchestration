"""Tests for hooks/SubagentStop/desktop_notification.py."""

import os
import shutil
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
HOOK = PROJECT_ROOT / "hooks" / "SubagentStop" / "desktop_notification.py"
_UV = shutil.which("uv") or "uv"


def _run(env_extra: dict[str, str] | None = None) -> tuple[str, str, int]:
    """Run the hook with optional extra env vars, return (stdout, stderr, rc)."""
    env = os.environ.copy()
    # Ensure clean baseline — strip any inherited notification flag
    env.pop("CLAUDE_DESKTOP_NOTIFY", None)
    env.pop("SUBAGENT_STATUS", None)
    env.pop("SUBAGENT_TYPE", None)
    if env_extra:
        env.update(env_extra)
    result = subprocess.run(  # noqa: S603
        [_UV, "run", "--no-project", "--script", str(HOOK)],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(PROJECT_ROOT),
        timeout=15,
    )
    return result.stdout, result.stderr, result.returncode


class TestDesktopNotificationDisabled:
    def test_disabled_when_env_var_not_set(self) -> None:
        """Returns 0 and does nothing when CLAUDE_DESKTOP_NOTIFY is not set."""
        _, _, rc = _run()
        assert rc == 0  # noqa: S101

    def test_disabled_when_env_var_zero(self) -> None:
        """Returns 0 when CLAUDE_DESKTOP_NOTIFY=0."""
        _, _, rc = _run({"CLAUDE_DESKTOP_NOTIFY": "0"})
        assert rc == 0  # noqa: S101

    def test_disabled_when_env_var_wrong_value(self) -> None:
        """Returns 0 when CLAUDE_DESKTOP_NOTIFY has a non-'1' value."""
        _, _, rc = _run({"CLAUDE_DESKTOP_NOTIFY": "true"})
        assert rc == 0  # noqa: S101


class TestDesktopNotificationStatusFilter:
    def test_skips_when_status_not_completed(self) -> None:
        """Returns 0 without firing when SUBAGENT_STATUS is not 'completed'."""
        _, _, rc = _run(
            {
                "CLAUDE_DESKTOP_NOTIFY": "1",
                "SUBAGENT_STATUS": "error",
            }
        )
        assert rc == 0  # noqa: S101

    def test_skips_when_status_empty(self) -> None:
        """Returns 0 without firing when SUBAGENT_STATUS is absent."""
        _, _, rc = _run({"CLAUDE_DESKTOP_NOTIFY": "1"})
        assert rc == 0  # noqa: S101

    def test_skips_when_status_running(self) -> None:
        """Returns 0 without firing when SUBAGENT_STATUS is 'running'."""
        _, _, rc = _run(
            {
                "CLAUDE_DESKTOP_NOTIFY": "1",
                "SUBAGENT_STATUS": "running",
            }
        )
        assert rc == 0  # noqa: S101


class TestDesktopNotificationFires:
    def test_returns_zero_on_completed_status(self) -> None:
        """Returns 0 when CLAUDE_DESKTOP_NOTIFY=1 and SUBAGENT_STATUS=completed.

        The notification may or may not display depending on the OS environment,
        but the hook must always return 0 (never block workflow).
        """
        _, _, rc = _run(
            {
                "CLAUDE_DESKTOP_NOTIFY": "1",
                "SUBAGENT_STATUS": "completed",
                "SUBAGENT_TYPE": "code-reviewer",
            }
        )
        assert rc == 0  # noqa: S101

    def test_returns_zero_without_subagent_type(self) -> None:
        """Returns 0 even when SUBAGENT_TYPE is absent (uses default label)."""
        _, _, rc = _run(
            {
                "CLAUDE_DESKTOP_NOTIFY": "1",
                "SUBAGENT_STATUS": "completed",
            }
        )
        assert rc == 0  # noqa: S101
