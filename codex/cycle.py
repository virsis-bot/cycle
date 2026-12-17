"""Translate Codex lifecycle events into Cycle's local hook protocol."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

hooks = Path(__file__).resolve().parent
root = hooks.parent.parent


def run(script, data):
    result = subprocess.run(
        ["bash", str(hooks / script)], input=json.dumps(data), text=True,
        cwd=root, env=dict(os.environ, CLAUDE_PROJECT_DIR=str(root)),
        stdout=subprocess.PIPE,
    )
    if result.returncode:
        raise SystemExit(2)


def main():
    data = json.load(sys.stdin)
    event = data["hook_event_name"]
    if event == "UserPromptSubmit":
        prompt = data["prompt"].strip()
        if re.match(r"^\$cycle(?:\s|$)", prompt):
            run("dev-mode.sh", dict(data, prompt="/dev" + prompt[6:]))
    elif event == "Stop":
        run("verify-stop.sh", data)
    elif event == "PreToolUse":
        cmd = data["tool_input"]["command"]
        if not isinstance(cmd, str) or not cmd.strip():
            raise ValueError
        if data["tool_name"] == "Bash":
            run("guard.sh", data)
        elif data["tool_name"] == "apply_patch":
            paths = re.findall(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", cmd, re.M)
            if not paths:
                raise ValueError
            for name in paths:
                path = (Path(data.get("cwd") or root) / name.strip()).resolve()
                if not path.is_relative_to(root):
                    raise ValueError
                run("guard.sh", dict(data, tool_name="Write", tool_input={"file_path": str(path)}))
        else:
            raise ValueError
    else:
        raise ValueError
    print("{}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Cycle: cannot validate event", type(error).__name__, file=sys.stderr)
        sys.exit(2)
