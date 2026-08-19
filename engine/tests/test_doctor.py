"""Tests for the doctor readiness report."""

from studio_core.doctor import CheckResult, format_report, run_doctor


def test_format_report_includes_status():
    results = [
        CheckResult(name="ffmpeg on PATH", passed=True, detail="ok"),
        CheckResult(name="ComfyUI reachable", passed=False, detail="connection refused"),
    ]
    report = format_report(results)
    assert "PASS" in report
    assert "FAIL" in report
    assert "1/2 checks passed" in report


def test_run_doctor_returns_checks():
    results = run_doctor()
    names = {r.name for r in results}
    assert "ffmpeg on PATH" in names
    assert "STUDIO_SHARED_ROOT writable" in names
    assert "Music 3 (optional)" in names
    assert all(isinstance(r, CheckResult) for r in results)
