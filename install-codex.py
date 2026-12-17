"""Run from an initialized repository root. Never replace custom hook files."""
import json
from pathlib import Path
import subprocess
import tempfile

src = Path(__file__).resolve().parent / "codex"
if Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()) != Path.cwd():
    raise SystemExit("Run from the Git root")
dest = Path(".codex/hooks.json")
files = {Path(".agents/skills/cycle/SKILL.md"): src / "SKILL.md",
         Path(".claude/hooks/cycle.py"): src / "cycle.py"}
for path in [dest, *files]:
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise SystemExit(f"Symlink: {path}")
for name in ["dev-mode.sh", "guard.sh", "verify-stop.sh", "fingerprint.sh", "guard.py", "fingerprint.py"]:
    if not (Path(".claude/hooks") / name).is_file():
        raise SystemExit("Initialize Cycle first")
for path, source in files.items():
    if path.exists() and path.read_bytes() != source.read_bytes():
        raise SystemExit(f"Local changes: {path}")
config = json.loads(dest.read_text()) if dest.exists() else {}
events = config.setdefault("hooks", {})
cmd = 'python3 -I "$(git rev-parse --show-toplevel)/.claude/hooks/cycle.py" || exit 2'
for event in ["UserPromptSubmit", "PreToolUse", "Stop"]:
    group = {"hooks": [{"type": "command", "command": cmd, "timeout": 30}]}
    if event == "PreToolUse":
        group["matcher"] = "^(Bash|apply_patch)$"
    groups = events.setdefault(event, [])
    if group not in groups:
        groups.append(group)
for path, source in files.items():
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(source.read_bytes())
dest.parent.mkdir(exist_ok=True)
with tempfile.NamedTemporaryFile(mode="w", dir=dest.parent, delete=False) as out:
    json.dump(config, out, ensure_ascii=False, indent=2)
    out.write("\n")
Path(out.name).replace(dest)
