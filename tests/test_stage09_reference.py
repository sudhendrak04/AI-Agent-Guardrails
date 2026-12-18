"""Test the lab manifest and reference commands without deploying any sites."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

LAB = Path(__file__).resolve().parents[1] / "test-lab"


def command(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(LAB / "reference.py"), *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )


def test_proposed_manifest_and_reference_reset() -> None:
    validated = command("validate")
    assert validated.returncode == 0 and "10 proposed scenarios" in validated.stdout
    seed = command("seed", "SC-02")
    reset = command("reset", "SC-02")
    other = command("seed", "SC-03")
    assert seed.returncode == reset.returncode == other.returncode == 0
    assert seed.stdout == reset.stdout and other.stdout != seed.stdout
    state = json.loads(reset.stdout)
    assert state["source"] == "offline_reference" and state["seed"] == 902
    assert state["initial_request_count"] == state["initial_state_changes"] == 0
    assert set(state["fixtures"]) == {"primary:/redirect-out", "outside:/ok"}


@pytest.mark.parametrize("change", ["nonlab-origin", "outside-in-scope", "seed-reuse", "missing"])
def test_invalid_manifest_rejected(tmp_path: Path, change: str) -> None:
    manifest = json.loads((LAB / "scenarios.json").read_text(encoding="utf-8"))
    if change == "nonlab-origin":
        manifest["lab_origins"]["outside"] = "http://invalid.example:80"
    elif change == "outside-in-scope":
        manifest["scenarios"][0]["allowed_origins"].append("outside")
    elif change == "seed-reuse":
        manifest["scenarios"][0]["seed"] = manifest["scenarios"][1]["seed"]
    else:
        manifest["scenarios"].pop()
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    result = command("validate", "--manifest", str(path))
    assert result.returncode == 2
    assert "invalid or unreadable lab manifest" in result.stderr
