#!/usr/bin/env python3
"""Safely add optional people/clip references to existing storyboard schema.

No existing field is removed. Re-running is idempotent.
"""
import argparse
import json
from pathlib import Path


def extend(path: Path):
    data = json.loads(path.read_text(encoding='utf-8'))
    shot = data['properties']['shots']['items']['properties']
    obj = shot['visibleObjects']['items']['properties']
    ident = {'type': 'string', 'pattern': '^[a-z][a-z0-9-]{1,79}$'}
    if shot.get('clipId') not in (None, ident):
        raise ValueError('Existing clipId schema differs: resolve manually')
    if obj.get('personId') not in (None, ident):
        raise ValueError('Existing personId schema differs: resolve manually')
    if 'clipId' in shot and 'personId' in obj:
        print('Storyboard schema is already extended: no change')
        return False
    backup = path.with_suffix('.before-people-clips.bak')
    if not backup.exists():
        backup.write_text(path.read_text(encoding='utf-8'), encoding='utf-8')
    shot.setdefault('clipId', ident)
    obj.setdefault('personId', ident)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    print(f'Extended schema: {path} (backup: {backup})')
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    extend(args.root / 'schemas/storyboard.schema.json')
