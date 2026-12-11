"""Small JSON files under ~/.claude/outlook-action-board/ (override with BOARD_HOME)."""
import json
import os
from pathlib import Path


def home():
    return Path(os.environ.get('BOARD_HOME') or Path.home() / '.claude' / 'outlook-action-board')


def load(name, default):
    try:
        return json.loads((home() / name).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def save(name, data, private=False):
    """Write atomically. A failed write keeps the old file and leaves no temp file."""
    d = home()
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f'{name}.{os.getpid()}.tmp'
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600 if private else 0o644)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        if private:
            os.chmod(tmp, 0o600)
        os.replace(tmp, d / name)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
