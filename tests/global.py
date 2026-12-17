"""Изолированная проверка глобальной установки и специальных файлов."""
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    env = dict(os.environ, HOME=tmp)
    def install():
        return subprocess.run(["bash", root / "install.sh"], env=env, timeout=10).returncode

    agent = home / ".claude/agents/reviewer.md"
    agent.parent.mkdir(parents=True)
    agent.write_text("custom")
    assert install() != 0 and agent.read_text() == "custom"
    assert not (home / ".claude/skills/dev").exists()
    agent.unlink()
    assert install() == 0 and install() == 0
    assert not list(home.rglob("*.bak.*"))
    project = home / "repo"
    project.mkdir()
    os.mkfifo(project / "fifo")
    link = project / "link"
    link.symlink_to(agent)
    def fingerprint():
        return subprocess.check_output(["python3", "-I", root / "project/.claude/hooks/fingerprint.py", project], timeout=5)

    before = fingerprint()
    agent.write_text("external")
    assert fingerprint() == before
    link.unlink()
    link.symlink_to("another")
    assert fingerprint() != before
print("global + fingerprint OK")
