#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# ///
"""
SubagentStop Hook: Desktop notification on subagent completion (cross-platform)

Sends an OS-native desktop notification when a subagent finishes successfully.
Controlled by CLAUDE_DESKTOP_NOTIFY=1 environment variable.
"""

import io
import logging
import os
import subprocess
import sys

# Force UTF-8 output on Windows (fixes emoji encoding errors)
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

logger = logging.getLogger(__name__)


def _sanitize(text: str) -> str:
    """Remove characters that could break shell/script injection."""
    return text.replace('"', "'").replace("`", "").replace("\\", "")


def _notify_macos(title: str, body: str) -> None:
    """Send notification via osascript on macOS."""
    safe_title = _sanitize(title)
    safe_body = _sanitize(body)
    script = f'display notification "{safe_body}" with title "{safe_title}"'
    subprocess.run(  # noqa: S603
        ["osascript", "-e", script],  # noqa: S607
        capture_output=True,
        timeout=5,
    )


def _notify_linux(title: str, body: str) -> None:
    """Send notification via notify-send on Linux."""
    subprocess.run(  # noqa: S603
        ["notify-send", _sanitize(title), _sanitize(body)],  # noqa: S607
        capture_output=True,
        timeout=5,
    )


def _notify_windows(title: str, body: str) -> None:
    """Send notification via PowerShell toast on Windows."""
    safe_title = _sanitize(title)
    safe_body = _sanitize(body)
    ps_script = (
        f"[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, "
        f"ContentType = WindowsRuntime] | Out-Null; "
        f"$template = [Windows.UI.Notifications.ToastNotificationManager]"
        f"::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02); "
        f"$template.SelectSingleNode('//text[@id=1]').InnerText = '{safe_title}'; "
        f"$template.SelectSingleNode('//text[@id=2]').InnerText = '{safe_body}'; "
        f"$toast = [Windows.UI.Notifications.ToastNotification]::new($template); "
        f"[Windows.UI.Notifications.ToastNotificationManager]"
        f"::CreateToastNotifier('Claude Code').Show($toast)"
    )
    subprocess.run(  # noqa: S603
        ["powershell", "-NonInteractive", "-Command", ps_script],  # noqa: S607
        capture_output=True,
        timeout=5,
    )


def main() -> int:
    """Main entry point."""
    if os.environ.get("CLAUDE_DESKTOP_NOTIFY") != "1":
        return 0

    subagent_status = os.environ.get("SUBAGENT_STATUS", "")
    if subagent_status != "completed":
        return 0

    subagent_type = os.environ.get("SUBAGENT_TYPE", "subagent")
    title = "Claude Code"
    body = f"Agent completed: {subagent_type}"

    try:
        if sys.platform == "darwin":
            _notify_macos(title, body)
        elif sys.platform.startswith("linux"):
            _notify_linux(title, body)
        elif sys.platform == "win32":
            _notify_windows(title, body)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        logger.warning("Desktop notification failed (non-fatal): %s", exc)

    return 0


if __name__ == "__main__":
    sys.exit(main())
