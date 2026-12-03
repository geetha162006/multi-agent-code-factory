import os, subprocess, sys, tempfile, time, xml.etree.ElementTree as ET
from pathlib import Path
from app.schemas import ExecutionResult, TestOutcome

def execute_tests(code: str, tests: str, timeout: int = 30) -> ExecutionResult:
    """Run generated artifacts in a separate process and temporary working directory.

    This is a basic isolation boundary, not a hardened security sandbox. Do not run
    untrusted code on a machine with sensitive files or credentials.
    """
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="brd2code-") as td:
        wd = Path(td)
        (wd / "solution.py").write_text(code, encoding="utf-8")
        (wd / "test_solution.py").write_text(tests, encoding="utf-8")
        report = wd / "report.xml"
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8",
               "PYTHONPATH": str(wd), "HOME": str(wd)}
        cmd = [sys.executable, "-I", "-m", "pytest", "test_solution.py", "-q",
               f"--junitxml={report}", "-p", "no:cacheprovider"]
        # -I ignores PYTHONPATH, so run with cwd and explicit project path via cwd-local imports.
        cmd = [sys.executable, "-m", "pytest", "test_solution.py", "-q",
               f"--junitxml={report}", "-p", "no:cacheprovider"]
        try:
            proc = subprocess.run(cmd, cwd=wd, env=env, capture_output=True, text=True,
                                  timeout=timeout, check=False)
        except subprocess.TimeoutExpired as exc:
            return ExecutionResult(status="timeout", duration_seconds=time.monotonic()-started,
                stdout=(exc.stdout or "")[:20000] if isinstance(exc.stdout, str) else "",
                stderr=(exc.stderr or "")[:20000] if isinstance(exc.stderr, str) else "",
                totals={"passed":0,"failed":0,"error":0,"skipped":0})
        duration = time.monotonic() - started
        if not report.exists():
            return ExecutionResult(status="report_missing", exit_code=proc.returncode,
                duration_seconds=duration, stdout=proc.stdout[-20000:], stderr=proc.stderr[-20000:],
                totals={"passed":0,"failed":0,"error":0,"skipped":0})
        try:
            root = ET.parse(report).getroot()
        except ET.ParseError:
            return ExecutionResult(status="crashed", exit_code=proc.returncode, duration_seconds=duration,
                stdout=proc.stdout[-20000:], stderr=proc.stderr[-20000:])
        outcomes, totals = [], {"passed":0,"failed":0,"error":0,"skipped":0}
        for case in root.iter("testcase"):
            fail = case.find("failure"); err = case.find("error"); skip = case.find("skipped")
            outcome = "failed" if fail is not None else "error" if err is not None else "skipped" if skip is not None else "passed"
            node = fail if fail is not None else err if err is not None else skip
            message = ((node.get("message") or node.text or "")[:2000]) if node is not None else None
            outcomes.append(TestOutcome(test_name=case.get("name","unknown"), outcome=outcome,
                duration_seconds=float(case.get("time",0)), message=message))
            totals[outcome] += 1
        return ExecutionResult(status="ok", exit_code=proc.returncode, duration_seconds=duration,
            stdout=proc.stdout[-20000:], stderr=proc.stderr[-20000:], outcomes=outcomes, totals=totals)
