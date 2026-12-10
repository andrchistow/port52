import os
import resource
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

BWRAP = shutil.which("bwrap")
PYTHON = shutil.which("python3") or "/usr/bin/python3"
MAX_OUTPUT = 64 * 1024


def _limits() -> None:
    try:
        resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
        resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
    except (ValueError, OSError):
        pass


def _sandbox_command(workdir: Path) -> list[str]:
    command = [
        BWRAP,
        "--unshare-all",
        "--die-with-parent",
        "--ro-bind", "/usr", "/usr",
        "--ro-bind", "/lib", "/lib",
    ]
    if Path("/lib64").exists():
        command += ["--ro-bind", "/lib64", "/lib64"]
    command += [
        "--ro-bind", str(workdir), "/work",
        "--dev", "/dev",
        "--proc", "/proc",
        "--tmpfs", "/tmp",
        "--chdir", "/work",
        "--clearenv",
        "--setenv", "PYTHONIOENCODING", "utf-8",
        "--setenv", "HOME", "/tmp",
        "--setenv", "PATH", "/usr/bin",
        PYTHON, "-I", "main.py",
    ]
    return command


def run_code_tests(code: str, tests: list[dict]) -> dict:
    """Запускает код в bubblewrap. Без bwrap решение уходит на ручную проверку."""
    if not tests:
        return {"status": "pending_review", "score": 0.0, "results": [], "runner_ms": 0}
    if not BWRAP:
        return {"status": "pending_review", "score": 0.0, "results": [], "runner_ms": 0}

    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="kit-judge-") as directory:
        workdir = Path(directory)
        (workdir / "main.py").write_text(code, encoding="utf-8")
        results = []
        weighted_total = 0.0
        weighted_passed = 0.0
        for index, test in enumerate(tests, start=1):
            weight = float(test.get("weight") or 1.0)
            weighted_total += weight
            name = "Скрытый тест" if test.get("is_hidden") else test.get("name") or f"Тест {index}"
            try:
                completed = subprocess.run(
                    _sandbox_command(workdir),
                    input=test.get("input") or "",
                    text=True,
                    capture_output=True,
                    timeout=min(5.0, max(0.5, float(test.get("timeout_ms") or 3000) / 1000)),
                    preexec_fn=_limits,
                    start_new_session=True,
                )
            except subprocess.TimeoutExpired:
                results.append({"name": name, "passed": False, "error": "timeout"})
                continue
            except (OSError, subprocess.SubprocessError):
                # Нет user namespaces/bwrap на хостинге — не врём, отправляем автору.
                return {"status": "pending_review", "score": 0.0, "results": results, "runner_ms": int((time.monotonic() - started) * 1000)}

            actual = (completed.stdout or "")[:MAX_OUTPUT].strip()
            expected = (test.get("expected") or "").strip()
            passed = completed.returncode == 0 and actual == expected
            if passed:
                weighted_passed += weight
            results.append(
                {
                    "name": name,
                    "passed": passed,
                    "error": None if passed else "output_mismatch" if completed.returncode == 0 else "runtime_error",
                }
            )
        score = weighted_passed / weighted_total if weighted_total else 0.0
        status = "passed" if score >= 0.999 else "failed"
        return {
            "status": status,
            "score": score,
            "results": results,
            "runner_ms": int((time.monotonic() - started) * 1000),
        }
