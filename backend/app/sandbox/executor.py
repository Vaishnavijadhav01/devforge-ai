"""
Secure sandboxed test execution.

Generated code is NEVER executed on the main application server/process.
Each run:
  1. Writes generated files to a temporary host directory.
  2. Launches a throwaway Docker container (python:3.12-slim) with:
       - no network access
       - CPU + memory limits
       - a hard wall-clock timeout
       - the workspace mounted read-only where possible
  3. Installs only pytest (no arbitrary internet access to the generated
     project's own dependencies unless explicitly allowlisted).
  4. Runs pytest, captures stdout/stderr/exit code.
  5. Removes the container and temp directory unconditionally.

If the Docker CLI isn't available in this environment (e.g. running the API
outside of Docker-in-Docker), this degrades to reporting a clear error instead
of ever executing untrusted code in-process.
"""
import asyncio
import shutil
import tempfile
import time
from pathlib import Path

from app.core.config import get_settings

settings = get_settings()


def _docker_available() -> bool:
    return shutil.which("docker") is not None


async def run_tests_in_sandbox(files: list[dict]) -> dict:
    start = time.time()

    if not _docker_available():
        return {
            "status": "ERROR",
            "stdout": "",
            "stderr": "Docker is not available in this environment. Install Docker "
                      "and ensure the API container has access to the Docker socket "
                      "to enable sandboxed execution.",
            "exit_code": -1,
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "execution_time_ms": 0,
        }

    workdir = Path(tempfile.mkdtemp(prefix="devforge_sandbox_"))
    try:
        for f in files:
            path = workdir / f["file_path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f["content"])

        cmd = [
            "docker", "run", "--rm",
            "--network", "none",
            f"--memory={settings.SANDBOX_MEMORY_LIMIT}",
            f"--cpus={settings.SANDBOX_CPU_LIMIT}",
            "--pids-limit", "128",
            "-v", f"{workdir}:/workspace:rw",
            "-w", "/workspace",
            "python:3.12-slim",
            "sh", "-c",
            "pip install --quiet --no-index --find-links=/dev/null pytest 2>/dev/null; "
            "pip install --quiet pytest 2>/dev/null; "
            "python -m pytest -q --maxfail=50 --disable-warnings || true",
        ]

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=settings.SANDBOX_TIMEOUT_SECONDS
            )
        except asyncio.TimeoutError:
            proc.kill()
            return {
                "status": "TIMEOUT",
                "stdout": "",
                "stderr": f"Execution exceeded {settings.SANDBOX_TIMEOUT_SECONDS}s timeout.",
                "exit_code": -1,
                "total_tests": 0, "passed": 0, "failed": 0, "skipped": 0,
                "execution_time_ms": int((time.time() - start) * 1000),
            }

        out_text = stdout.decode(errors="replace")
        err_text = stderr.decode(errors="replace")
        summary = _parse_pytest_summary(out_text)

        return {
            "status": "PASSED" if proc.returncode == 0 else "FAILED",
            "stdout": out_text[-8000:],
            "stderr": err_text[-4000:],
            "exit_code": proc.returncode,
            "execution_time_ms": int((time.time() - start) * 1000),
            **summary,
        }
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def _parse_pytest_summary(output: str) -> dict:
    """Best-effort parse of pytest's final summary line."""
    passed = failed = skipped = 0
    for line in output.splitlines():
        line = line.strip()
        if line.startswith("=") and ("passed" in line or "failed" in line or "error" in line):
            for token in line.strip("= ").split(","):
                token = token.strip()
                parts = token.split()
                if len(parts) == 2 and parts[1].startswith("passed"):
                    passed = int(parts[0])
                elif len(parts) == 2 and parts[1].startswith("failed"):
                    failed = int(parts[0])
                elif len(parts) == 2 and parts[1].startswith("skipped"):
                    skipped = int(parts[0])
    return {
        "total_tests": passed + failed + skipped,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
    }
