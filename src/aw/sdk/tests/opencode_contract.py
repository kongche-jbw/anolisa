"""Check the OpenCode server plugin against an installed AW SDK and Service."""

import json
from pathlib import Path
import shutil
import subprocess

from direct_contract import exchange
from source_contract import source_service


PLUGIN = Path(__file__).resolve().parents[1] / "examples/opencode.mjs"
EVENTS = ("tool.before", "tool.after")


def test_plugin(binary: str, root: Path, environment: dict[str, str]) -> None:
    case = root / "opencode"
    case.mkdir(mode=0o700)
    shutil.copyfile(PLUGIN, case / "opencode.mjs")
    consumer = Path(__file__).with_name("opencode-consumer.mjs")
    shutil.copyfile(consumer, case / consumer.name)
    with source_service(binary, case, EVENTS, record_ids=True) as (control, endpoint, log):
        result = subprocess.run(
            ["node", consumer.name], cwd=case, env=dict(environment, AW_SOCKET=str(endpoint)),
            text=True, capture_output=True, timeout=15,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert exchange(control, None, {"method": "status"})["result"]["bindings"] == 0
        rows = [json.loads(line) for line in log.read_text().splitlines()]
        assert len(rows) == 6, rows
        assert all(row["call_id"] == "shared" for row in rows)
        for name in ("left", "right"):
            pair = [row for row in rows if row["session_id"] == name]
            assert [row["event"] for row in pair] == list(EVENTS)
            assert all(row["tool"] == "read" and row["input"] == {"path": name} for row in pair)
            assert pair[-1]["result"] == name
        assert [(row["event"], row["session_id"]) for row in rows[-2:]] == [
            ("tool.before", "blocked"), ("tool.before", "failed"),
        ]
