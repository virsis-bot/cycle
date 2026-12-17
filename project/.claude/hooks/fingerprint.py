"""Отпечаток исходников без Git. До 256 КиБ включительно читаем содержимое,
выше используем метаданные. Для ссылок учитываем путь назначения без чтения
внешних файлов. Сокеты и FIFO не открываем."""
import stat
import os, sys, hashlib

ROOT = os.path.realpath(sys.argv[1] if len(sys.argv) > 1 else ".")
# пропускаем только то, что не может содержать написанный руками код
SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox",
        ".pytest_cache", ".mypy_cache", ".ruff_cache", ".gradle", ".claude"}
# файлы процесса, а не кода: только в корне
STATE = {"PLAN.md", "NOTES.md", "LOG.md", "HANDOFF.md", "SPEC.md", ".DS_Store"}
BIG = 262144
h = hashlib.sha256()


def add(path, rel):
    try:
        st = os.lstat(path)
    except OSError:
        return
    h.update(rel.encode("utf-8", "replace")); h.update(b"\0")
    h.update(str(st.st_size).encode()); h.update(b"\0")
    h.update(str(st.st_mode).encode() + b"\0")
    if stat.S_ISLNK(st.st_mode):
        h.update(os.fsencode(os.readlink(path)))
    elif not stat.S_ISREG(st.st_mode):
        pass
    elif st.st_size <= BIG:
        try:
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
        except OSError:
            h.update(str(st.st_mtime_ns).encode())
    else:
        # крупные файлы не читаем целиком: st_ctime_ns обновляется при любой записи
        # и, в отличие от mtime, не выставляется утилитой touch
        h.update(("%d:%d:%d" % (st.st_mtime_ns, st.st_ctime_ns, st.st_ino)).encode())
    h.update(b"\0")


for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = sorted(d for d in dirnames if d not in SKIP)
    for fn in sorted(filenames):
        p = os.path.join(dirpath, fn)
        r = os.path.relpath(p, ROOT)
        if r in STATE:            # только корневые, не любой src/PLAN.md
            continue
        add(p, r)
hooks = os.path.join(ROOT, ".claude", "hooks")
if not os.path.islink(os.path.dirname(hooks)) and not os.path.islink(hooks) and os.path.isdir(hooks):
    for fn in sorted(os.listdir(hooks)):
        add(os.path.join(hooks, fn), os.path.join(".claude/hooks", fn))
print(h.hexdigest())
