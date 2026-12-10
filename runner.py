"""Hidden JUnit/Maven test runner."""
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET

from config import BASE


def run_hidden_test(worktree, task, timeout=600):
    """Copy the hidden test into the worktree and run it. Return (passed, detail)."""
    test_src = BASE / "tests" / f"{task['test_class']}.java"
    pkg_path = task["test_package"].replace(".", "/")
    dest = (worktree / "src" / "test" / "java" / pkg_path
            / f"{task['test_class']}.java")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(test_src, dest)
    env = dict(os.environ)
    mvnw = (str((worktree / "mvnw.cmd").resolve())
            if os.name == "nt" else "./mvnw")
    cmd = [mvnw, "-o", "-q",
           f"-Dtest={task['test_class']}", "-DfailIfNoTests=false", "test"]
    try:
        r = subprocess.run(cmd, cwd=worktree, capture_output=True,
                           text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return False, f"test run timed out after {timeout}s"
    # Surefire report filename uses the fully-qualified class name.
    report = (worktree / "target" / "surefire-reports"
              / f"TEST-{task['test_package']}.{task['test_class']}.xml")
    if report.exists():
        # Parse attributes independently: surefire does not guarantee
        # attribute order (errors can come before failures).
        try:
            root = ET.parse(report).getroot()
            total = int(root.get("tests", 0))
            failures = int(root.get("failures", 0))
            errors = int(root.get("errors", 0))
        except ET.ParseError:
            total, failures, errors = 0, 0, 0
        if total == 0:
            return False, "surefire ran 0 tests"
        if failures == 0 and errors == 0:
            return True, f"{total}/{total} tests passed"
        return False, f"{total - failures - errors}/{total} tests passed"
    if r.returncode == 0:
        return True, "maven exit 0 (no surefire report found)"
    return False, (f"maven exit {r.returncode}: "
                   + (r.stderr or r.stdout)[-1000:])
