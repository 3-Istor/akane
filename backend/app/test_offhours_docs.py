"""The off-hours window the docs give is the one deploy/*.yaml sets (the yaml is the truth)."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _hour(cron: str) -> str:
    minute, hour = cron.split()[:2]
    return f"{int(hour):02d}:{int(minute):02d}"


@pytest.mark.skipif(not (ROOT / "deploy" / "values-backend.yaml").exists() or not (ROOT / "AGENTS.md").exists(),
                    reason="the repository root is not here (CI runs the backend tests in its own image)")
def test_agents_md_gives_the_offhours_window_of_the_deploy_values():
    windows = set()
    for name in ("values-backend.yaml", "values-frontend.yaml"):
        text = (ROOT / "deploy" / name).read_text(encoding="utf-8")
        sleep = re.search(r'sleepAt:\s*"([^"]+)"', text).group(1)
        wake = re.search(r'wakeAt:\s*"([^"]+)"', text).group(1)
        windows.add((_hour(sleep), _hour(wake)))
    assert len(windows) == 1, windows
    sleep, wake = windows.pop()
    for doc in ("AGENTS.md", ".claude/skills/using-cnp-services/SKILL.md"):
        text = " ".join((ROOT / doc).read_text(encoding="utf-8").split())
        assert f"from {sleep} to {wake} Europe/Paris" in text or f"({sleep} to {wake} Europe/Paris)" in text, doc
