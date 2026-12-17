"""Integration with real Git and shell hooks, simulated Codex events."""
import json
from pathlib import Path
import subprocess as sp
import tempfile

kit = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    def call(*args):
        sp.run(args, cwd=root, check=True, stdout=sp.DEVNULL)
    call("git", "init", "-q")
    call("bash", kit / "init-project.sh")
    cfg = root / ".codex/hooks.json"
    cfg.parent.mkdir()
    cfg.write_text('{"hooks":{"Stop":[{"hooks":[]}]}}')
    for _ in range(2):
        call("python3", kit / "install-codex.py")
    hooks = json.loads(cfg.read_text())["hooks"]
    assert len(hooks["Stop"]) == 2 and hooks["Stop"][0] == {"hooks":[]}

    def event(kind, expected=0, **kwargs):
        cmd = hooks[kind][-1]["hooks"][0]["command"]
        payload = dict(hook_event_name=kind, cwd=str(root), **kwargs)
        r = sp.run(["sh", "-c", cmd], input=json.dumps(payload), text=True, cwd=root, capture_output=True)
        assert r.returncode == expected, (r.returncode, r.stderr)
        if not expected:
            assert json.loads(r.stdout) == {}

    event("UserPromptSubmit", prompt="$cycle test")
    event("Stop", 2)
    for name, code in [("src/a.py", 0), ("verify.sh", 2), (".env", 2)]:
        event("PreToolUse", code, tool_name="apply_patch", tool_input={"command": f"*** Begin Patch\n*** Update File: a\n*** Move to: {name}\n*** End Patch"})
    event("PreToolUse", 2, tool_name="Bash", tool_input={"command":"git reset --hard"})
    event("PreToolUse", tool_name="Bash", tool_input={"command":"git status"})
    event("UserPromptSubmit", prompt="$cycle off")
    assert not (root / ".claude/dev-mode").exists()
    v = root / "verify.sh"
    v.write_text(v.read_text().replace("CHECKS=0", "CHECKS=1"))
    event("UserPromptSubmit", prompt="$cycle ok")
    call("bash", "verify.sh")
    event("Stop")
    assert not (root / ".claude/dev-mode").exists()
print("Codex event tests OK")
