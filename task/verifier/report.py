"""DOP-compliant verifier entrypoint for CalculiX (`calculix-2.23`) tasks.

Supports two flat `/tests/` layouts:
1. `/tests/grade.py` invoked as `python3 /tests/grade.py /app <result.json>`, writing
   `{"checks": {"name": {"passed": bool, "weight": 1.0, "note": str}}, "failure_category": str|None}`.
2. `/tests/test_outputs.py` executed via `pytest` with JUnit XML parsing.

Emits `/out/reward.json` using only DOP-whitelisted `failure_category` values.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

TESTS = os.environ.get("TESTS_DIR", "/tests")
APP = os.environ.get("APP_DIR", "/app")
OUT = os.environ.get("REWARD_OUT", "/out/reward.json")
JUNIT = os.environ.get("JUNIT_OUT", os.path.join(os.path.dirname(OUT) or "/out", "junit.xml"))
GRADE_TIMEOUT_S = int(os.environ.get("DOP_GRADE_TIMEOUT_S", "1740"))

ALLOWED_CATEGORIES = frozenset({
    "tampering",
    "not_measured",
    "build_failed",
    "tests_failed",
    "wrong_answer",
    "budget_breach",
    "no_answer_file",
})


def _write(payload: dict) -> None:
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)


def _norm_category(raw: str | None, strict: bool, default: str) -> str | None:
    if strict:
        return None
    if raw == "no_submission":
        return "no_answer_file"
    if raw in ALLOWED_CATEGORIES:
        return raw
    return default


def _run_grade_py(grade_py: str) -> int:
    if not os.path.isfile(os.path.join(APP, "answer.txt")):
        _write({
            "reward": 0.0,
            "strict_pass": False,
            "counters": {"checks_passed": 0, "checks_total": 0},
            "failure_category": "no_answer_file",
            "info": {"checks": [], "failed": [], "error": "/app/answer.txt is missing"},
        })
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        res_path = os.path.join(tmp, "grade.json")
        env = {**os.environ, "CCX_NPROC_EQUATION_SOLVER": "1"}
        try:
            proc = subprocess.run(
                [sys.executable, grade_py, APP, res_path],
                capture_output=True,
                text=True,
                cwd=TESTS,
                env=env,
                timeout=GRADE_TIMEOUT_S,
            )
            tail = (proc.stdout + proc.stderr)[-4000:]
        except subprocess.TimeoutExpired:
            _write({
                "reward": 0.0,
                "strict_pass": False,
                "counters": {"checks_passed": 0, "checks_total": 0},
                "failure_category": "budget_breach",
                "info": {"checks": [], "failed": [], "error": f"grade.py exceeded {GRADE_TIMEOUT_S}s"},
            })
            return 0

        if not os.path.isfile(res_path):
            print(f"grade.py did not write result JSON at {res_path} (rc={proc.returncode})", file=sys.stderr)
            if tail:
                print(tail, file=sys.stderr)
            return 1

        try:
            with open(res_path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"grade.py wrote unreadable JSON at {res_path}: {exc}", file=sys.stderr)
            if tail:
                print(tail, file=sys.stderr)
            return 1

        if not isinstance(data, dict):
            print(f"grade.py wrote non-object JSON ({type(data).__name__}) at {res_path}", file=sys.stderr)
            if tail:
                print(tail, file=sys.stderr)
            return 1

        checks = data.get("checks") or {}
        if not isinstance(checks, dict):
            print(f"grade.py wrote non-object 'checks' ({type(checks).__name__}) at {res_path}", file=sys.stderr)
            if tail:
                print(tail, file=sys.stderr)
            return 1

        names = list(checks.keys())
        total_w = 0.0
        earned_w = 0.0
        failed = []
        notes = {}
        for name, item in checks.items():
            if not isinstance(item, dict):
                item = {"passed": bool(item), "weight": 1.0}
            w = float(item.get("weight", 1.0))
            total_w += w
            if item.get("passed"):
                earned_w += w
            else:
                failed.append(name)
            if item.get("note"):
                notes[name] = str(item["note"])[:600]

        strict = bool(names) and not failed
        reward = 1.0 if strict else (earned_w / total_w if total_w > 0 else 0.0)
        if not strict and reward >= 1.0:
            reward = 0.999
        cat = _norm_category(data.get("failure_category"), strict, "wrong_answer")
        _write({
            "reward": round(reward, 6),
            "strict_pass": strict,
            "counters": {"checks_passed": len(names) - len(failed), "checks_total": len(names)},
            "failure_category": cat,
            "info": {
                "checks": names,
                "failed": failed,
                "check_notes": notes,
                "stdout_tail": tail[-3000:],
            },
        })
        return 0


def _run_pytest(suite: str) -> int:
    env = {**os.environ, "CCX_NPROC_EQUATION_SOLVER": "1"}
    os.makedirs(os.path.dirname(JUNIT) or ".", exist_ok=True)
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", f"--junitxml={JUNIT}", suite, "-rA", "-q"],
            capture_output=True,
            text=True,
            cwd=TESTS,
            env=env,
            timeout=GRADE_TIMEOUT_S,
        )
    except subprocess.TimeoutExpired:
        _write({
            "reward": 0.0,
            "strict_pass": False,
            "counters": {"checks_passed": 0, "checks_total": 0},
            "failure_category": "budget_breach",
            "info": {"checks": [], "failed": [], "error": f"pytest exceeded {GRADE_TIMEOUT_S}s"},
        })
        return 0

    tail = (proc.stdout + proc.stderr)[-6000:]
    try:
        cases = list(ET.parse(JUNIT).getroot().iter("testcase"))
    except (OSError, ET.ParseError):
        print(tail, file=sys.stderr)
        return 1
    names, failed, messages = [], [], {}
    for c in cases:
        name = f"test_outputs.py::{c.get('name')}"
        names.append(name)
        bad = [e for e in c if e.tag in ("failure", "error", "skipped")]
        if bad:
            failed.append(name)
            messages[name] = (bad[0].get("message") or bad[0].text or "")[-600:]
    total, passed = len(names), len(names) - len(failed)
    strict = total > 0 and not failed
    missing_ans = not os.path.isfile(os.path.join(APP, "answer.txt"))
    _write({
        "reward": passed / total if total else 0.0,
        "strict_pass": strict,
        "counters": {"checks_passed": passed, "checks_total": total},
        "failure_category": None if strict else ("no_answer_file" if missing_ans else "wrong_answer"),
        "info": {"failed": failed, "checks": names, "messages": messages, "stdout_tail": tail[-3000:]},
    })
    return 0


def main() -> int:
    grade_py = os.path.join(TESTS, "grade.py")
    if os.path.isfile(grade_py):
        return _run_grade_py(grade_py)
    return _run_pytest(os.path.join(TESTS, "test_outputs.py"))


if __name__ == "__main__":
    raise SystemExit(main())