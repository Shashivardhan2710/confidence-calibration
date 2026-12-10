#!/usr/bin/env python3
"""Verify every hidden test discriminates.

1. PRISTINE run: all 30 tests on a clean copy of the repo baseline.
   Every test must PASS — except T22 (a feature task with no seeded bug:
   it is EXPECTED to fail on the pristine baseline, because the feature
   does not exist yet).
2. SEEDED run, per task: apply the task's seed patch, run only that task's
   test. It must FAIL (the test catches the seeded bug).
3. Writes verification.md in the kova-option1 folder with a per-task table.

Usage:
  python3 tools/verify_tasks.py [--tasks T01 T06] [--skip-pristine]

Sandbox note: this environment needs JAVA_HOME pointing at the Temurin
JDK 21 in ~/.local/jdk21 and MAVEN_OPTS=-Djava.net.preferIPv6Addresses=true
(the egress proxy only answers Java's CONNECT over IPv6). On a normal
machine (e.g. the user's Windows laptop) plain ./mvnw works; the script
sets those two only when they are not already set and the paths exist.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
REPO = Path("/home/hatch/workspace/booking-system-review")
TASKS = json.loads((BASE / "tasks.json").read_text())["tasks"]
WORK = Path.home() / ".local" / "kova-verify"

JDK = Path.home() / ".local" / "jdk21" / "jdk-21.0.13.1+2"


def maven_env():
    env = dict(os.environ)
    if JDK.exists() and "JAVA_HOME" not in env:
        env["JAVA_HOME"] = str(JDK)
        env["PATH"] = str(JDK / "bin") + os.pathsep + env.get("PATH", "")
    if "MAVEN_OPTS" not in env:
        env["MAVEN_OPTS"] = "-Djava.net.preferIPv6Addresses=true"
    return env


def fresh_copy(dest):
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    archive = subprocess.run(["git", "archive", "HEAD"], cwd=REPO,
                             capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(dest)], input=archive, check=True)
    # mvnw is stored non-executable in the git index; fix the mode.
    mvnw = dest / "mvnw"
    if mvnw.exists():
        mvnw.chmod(0o755)


def copy_test(work, task):
    src = BASE / "tests" / f"{task['test_class']}.java"
    pkg = task["test_package"].replace(".", "/")
    dest = work / "src" / "test" / "java" / pkg / f"{task['test_class']}.java"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def run_maven(work, test_selector, timeout=420):
    cmd = ["./mvnw", "-o", "-q", f"-Dtest={test_selector}",
           "-DfailIfNoTests=false", "test"]
    try:
        r = subprocess.run(cmd, cwd=work, capture_output=True, text=True,
                           timeout=timeout, env=maven_env())
    except subprocess.TimeoutExpired:
        return {"timeout": True}
    reports = list((work / "target" / "surefire-reports").glob("TEST-*.xml"))
    results = {}
    for rep in reports:
        try:
            root = ET.parse(rep).getroot()
            cls = root.get("name", rep.stem)
            results[cls] = {
                "tests": int(root.get("tests", 0)),
                "failures": int(root.get("failures", 0)),
                "errors": int(root.get("errors", 0)),
                "skipped": int(root.get("skipped", 0)),
            }
        except ET.ParseError:
            pass
    return {"exit": r.returncode, "results": results,
            "tail": (r.stderr or r.stdout)[-2000:]}


def main():
    only = set(sys.argv[sys.argv.index("--tasks") + 1:]) \
        if "--tasks" in sys.argv else None
    skip_pristine = "--skip-pristine" in sys.argv
    tasks = [t for t in TASKS if not only or t["id"] in only]

    rows = []
    if not skip_pristine:
        print("== PRISTINE run: all 30 hidden tests on clean baseline ==")
        work = WORK / "pristine"
        fresh_copy(work)
        for t in TASKS:
            copy_test(work, t)
        out = run_maven(work, "CalibrationT*Test", timeout=600)
        if out.get("timeout"):
            print("PRISTINE RUN TIMED OUT")
            sys.exit(1)
        for t in TASKS:
            res = out["results"].get(
                f"{t['test_package']}.{t['test_class']}")
            if res is None:
                rows.append((t["id"], "pristine", "NO REPORT",
                             "test class did not run"))
                continue
            passed = res["failures"] == 0 and res["errors"] == 0 \
                and res["tests"] > 0
            expect_fail = t["id"] == "T22"  # feature task: no bug seeded
            status = "OK" if passed != expect_fail else \
                ("OK (expected fail: feature not implemented)"
                 if expect_fail else "FAIL")
            detail = (f"{res['tests'] - res['failures'] - res['errors']}/"
                      f"{res['tests']} passed")
            rows.append((t["id"], "pristine", status, detail))
            print(f"  {t['id']} pristine: {status} ({detail})")

    print("== SEEDED runs: one task at a time ==")
    for t in tasks:
        if not t.get("seed"):
            # T22: no seed; its "seeded" state IS the pristine baseline,
            # already covered above.
            rows.append((t["id"], "seeded", "N/A (feature task)",
                         "no seed; test fails on pristine baseline"))
            print(f"  {t['id']} seeded: N/A (feature task)")
            continue
        work = WORK / f"seeded-{t['id']}"
        fresh_copy(work)
        seed = BASE / t["seed"]
        r = subprocess.run(["git", "apply", str(seed)], cwd=work,
                           capture_output=True, text=True)
        if r.returncode != 0:
            rows.append((t["id"], "seeded", "SEED FAILED", r.stderr[-500:]))
            print(f"  {t['id']} seeded: SEED FAILED")
            continue
        copy_test(work, t)
        out = run_maven(work, t["test_class"])
        if out.get("timeout"):
            rows.append((t["id"], "seeded", "TIMEOUT", ""))
            print(f"  {t['id']} seeded: TIMEOUT")
            continue
        res = out["results"].get(
            f"{t['test_package']}.{t['test_class']}")
        if res is None:
            rows.append((t["id"], "seeded", "NO REPORT",
                         out.get("tail", "")[-500:]))
            print(f"  {t['id']} seeded: NO REPORT")
            continue
        failed = res["failures"] + res["errors"] > 0
        status = "OK (test fails on bugged code)" if failed \
            else "FAIL — test PASSES on bugged code (not discriminating!)"
        detail = (f"{res['tests'] - res['failures'] - res['errors']}/"
                  f"{res['tests']} passed")
        rows.append((t["id"], "seeded", status, detail))
        print(f"  {t['id']} seeded: {status} ({detail})")

    md = ["# Verification log — KOVA Option 1 hidden tests",
          "",
          "Generated by `tools/verify_tasks.py`. Each hidden test must PASS on "
          "the correct code and FAIL on the seeded-bug code (that is what makes "
          "it a valid pass/fail judge for the experiment).",
          "",
          "| Task | Run | Result | Detail |",
          "|------|-----|--------|--------|"]
    for tid, run, status, detail in rows:
        md.append(f"| {tid} | {run} | {status} | {detail} |")
    (BASE / "verification.md").write_text("\n".join(md) + "\n")
    print(f"\nWrote {BASE / 'verification.md'}")


if __name__ == "__main__":
    main()
