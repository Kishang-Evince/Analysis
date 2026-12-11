#!/usr/bin/env python3
"""Builds dist/<skill>.zip for every skill folder, with SKILL.md at the zip root, without tests, caches or the spike notes."""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / 'dist'
SKIP = {'tests', '__pycache__', 'dist', 'spike'}


def skills():
    return sorted(d for d in ROOT.iterdir() if d.is_dir() and (d / 'SKILL.md').exists())


def build():
    DIST.mkdir(exist_ok=True)
    out = []
    for src in skills():
        target = DIST / f'{src.name}.zip'
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(src.rglob('*')):
                rel = p.relative_to(src)
                if p.is_file() and not SKIP & set(rel.parts) and p.suffix != '.pyc':
                    z.write(p, rel.as_posix())
        out.append(target)
    return out


if __name__ == '__main__':
    for t in build():
        print(f'wrote {t}')
