"""Tests for new language handlers in hooks/compact_run.py (Ruby/Java)."""

import sys

import pytest  # pyright: ignore[reportMissingImports]

sys.path.insert(0, "hooks")
from compact_run import handle_gradle, handle_maven, handle_rspec  # noqa: E402


# ---------------------------------------------------------------------------
# handle_rspec
# ---------------------------------------------------------------------------
class TestHandleRspec:
    def test_rspec_success(self, capsys: pytest.CaptureFixture[str]) -> None:
        stdout = (
            "....\n\n"
            "Finished in 2.34 seconds (files took 0.5 seconds to load)\n"
            "15 examples, 0 failures\n"
        )
        code = handle_rspec(stdout, "", 0)
        assert code == 0  # noqa: S101
        out = capsys.readouterr().out
        assert "ok" in out  # noqa: S101
        assert "15 examples" in out  # noqa: S101
        assert "0 failures" in out  # noqa: S101

    def test_rspec_failure(self, capsys: pytest.CaptureFixture[str]) -> None:
        stdout = (
            "..F.\n\n"
            "Failures:\n\n"
            "  1) MyClass#my_method does something\n"
            "     Failure/Error: expect(result).to eq(42)\n"
            "       expected: 42\n"
            "            got: 0\n\n"
            "Finished in 1.23 seconds\n"
            "4 examples, 1 failure\n"
        )
        code = handle_rspec(stdout, "", 1)
        assert code == 1  # noqa: S101
        out = capsys.readouterr().out
        # Should show some failure content
        assert len(out) > 0  # noqa: S101

    def test_rspec_success_no_time(self, capsys: pytest.CaptureFixture[str]) -> None:
        stdout = "5 examples, 0 failures\n"
        code = handle_rspec(stdout, "", 0)
        assert code == 0  # noqa: S101
        out = capsys.readouterr().out
        assert "ok" in out  # noqa: S101
        assert "5 examples" in out  # noqa: S101

    def test_rspec_success_no_match(self, capsys: pytest.CaptureFixture[str]) -> None:
        stdout = "Everything passed.\n"
        code = handle_rspec(stdout, "", 0)
        assert code == 0  # noqa: S101
        out = capsys.readouterr().out
        assert "ok" in out  # noqa: S101
        assert "all passed" in out  # noqa: S101

    def test_rspec_failure_no_failures_section(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        stdout = "unexpected error output\n"
        stderr = "some error\n"
        code = handle_rspec(stdout, stderr, 1)
        assert code == 1  # noqa: S101
        captured = capsys.readouterr()
        assert "some error" in captured.err  # noqa: S101


# ---------------------------------------------------------------------------
# handle_gradle
# ---------------------------------------------------------------------------
class TestHandleGradle:
    def test_gradle_success(self, capsys: pytest.CaptureFixture[str]) -> None:
        stdout = (
            "> Task :test\n"
            "BUILD SUCCESSFUL in 12s\n"
            "4 actionable tasks: 2 executed, 2 up-to-date\n"
        )
        code = handle_gradle(stdout, "", 0)
        assert code == 0  # noqa: S101
        out = capsys.readouterr().out
        assert "ok" in out  # noqa: S101
        assert "BUILD SUCCESSFUL" in out  # noqa: S101
        assert "12s" in out  # noqa: S101

    def test_gradle_failure(self, capsys: pytest.CaptureFixture[str]) -> None:
        stdout = (
            "> Task :test FAILED\n"
            "\n"
            "FAILURE: Build failed with an exception.\n"
            "\n"
            "3 tests completed, 1 failed\n"
        )
        code = handle_gradle(stdout, "", 1)
        assert code == 1  # noqa: S101
        out = capsys.readouterr().out
        assert len(out) > 0  # noqa: S101
        assert "FAILED" in out or "FAILURE" in out or "failed" in out  # noqa: S101

    def test_gradle_success_no_tasks_line(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        stdout = "BUILD SUCCESSFUL in 5s\n"
        code = handle_gradle(stdout, "", 0)
        assert code == 0  # noqa: S101
        out = capsys.readouterr().out
        assert "ok" in out  # noqa: S101
        assert "BUILD SUCCESSFUL" in out  # noqa: S101

    def test_gradle_success_no_match(self, capsys: pytest.CaptureFixture[str]) -> None:
        stdout = "Tests passed!\n"
        code = handle_gradle(stdout, "", 0)
        assert code == 0  # noqa: S101
        out = capsys.readouterr().out
        assert "ok" in out  # noqa: S101
        assert "BUILD SUCCESSFUL" in out  # noqa: S101

    def test_gradle_failure_no_match_falls_back(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        stdout = "something went wrong\n"
        stderr = "error detail\n"
        code = handle_gradle(stdout, stderr, 1)
        assert code == 1  # noqa: S101
        captured = capsys.readouterr()
        assert "error detail" in captured.err  # noqa: S101


# ---------------------------------------------------------------------------
# handle_maven
# ---------------------------------------------------------------------------
class TestHandleMaven:
    def test_maven_success(self, capsys: pytest.CaptureFixture[str]) -> None:
        stdout = (
            "[INFO] Tests run: 5, Failures: 0, Errors: 0, Skipped: 0\n"
            "[INFO] BUILD SUCCESS\n"
            "[INFO] Total time:  3.456 s\n"
        )
        code = handle_maven(stdout, "", 0)
        assert code == 0  # noqa: S101
        out = capsys.readouterr().out
        assert "ok" in out  # noqa: S101
        assert "5" in out  # noqa: S101
        assert "0 failed" in out  # noqa: S101

    def test_maven_failure(self, capsys: pytest.CaptureFixture[str]) -> None:
        stdout = (
            "[INFO] Tests run: 3, Failures: 2, Errors: 0, Skipped: 0\n"
            "[ERROR] Tests run: 3, Failures: 2, Errors: 0, Skipped: 0\n"
            "[INFO] BUILD FAILURE\n"
        )
        code = handle_maven(stdout, "", 1)
        assert code == 1  # noqa: S101
        out = capsys.readouterr().out
        assert len(out) > 0  # noqa: S101

    def test_maven_success_no_tests_line(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        stdout = "[INFO] BUILD SUCCESS\n"
        code = handle_maven(stdout, "", 0)
        assert code == 0  # noqa: S101
        out = capsys.readouterr().out
        assert "ok" in out  # noqa: S101
        assert "BUILD SUCCESS" in out  # noqa: S101

    def test_maven_failure_no_match_falls_back(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        stdout = "something broke\n"
        stderr = "compile error\n"
        code = handle_maven(stdout, stderr, 1)
        assert code == 1  # noqa: S101
        captured = capsys.readouterr()
        assert "compile error" in captured.err  # noqa: S101
