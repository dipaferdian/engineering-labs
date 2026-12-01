#!/usr/bin/env python3
"""Browse approved media, select a clip, or edit the project's people and shot data."""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path

from validate import validate_project
from validate_people_clips import load

DOCUMENTS = ('people', 'clips', 'storyboard', 'script', 'timing', 'overlays')


def print_catalog(data):
    for person in load(data / 'people.json')['people']:
        print(f'{person["id"]}  {person["name"]}  [{person["verificationStatus"]}]')
        for index, role in enumerate(person['roles']):
            print(f'  Role {index}: {role["title"]} · {role["organization"]} · {role["dateRangeNote"]}')
    for clip in load(data / 'clips.json')['clips']:
        print(f'{clip["id"]}  {clip["personId"]}  {clip["clipMode"]}  '
              f'[{clip["approvalStatus"].upper().replace("-", "_")}]  {clip["mediaPath"] or ""}')
    for shot in load(data / 'storyboard.json')['shots']:
        print(f'{shot["id"]}  {shot["startSec"]:g}–{shot["endSec"]:g}s  {shot["clipId"] if "clipId" in shot else shot["assetPath"]}')


def select_clip(data, args):
    clips = load(data / 'clips.json')['clips']
    clip = next((clip for clip in clips if clip['id'] == args.clip), None)
    if clip is None or clip['approvalStatus'] != 'approved':
        raise ValueError(f'PERSON_CLIP_REQUIRED — select an approved clip from the catalog: {args.clip}')
    if len(clips) != len({clip['id'] for clip in clips}):
        raise ValueError('Resolve duplicate clip IDs before selecting a clip')
    board_file = data / 'storyboard.json'
    board = load(board_file)
    shot = next((shot for shot in board['shots'] if shot['id'] == args.shot), None)
    if shot is None:
        raise ValueError(f'Unknown shot: {args.shot}')
    if shot['visibleObjects']:
        raise ValueError('This shot has existing annotations. Use edit storyboard overlays to transfer them to the new media.')
    shot.update(clipId=clip['id'], assetKind='video', assetPath=clip['mediaPath'], assetLicense={
        'type': 'licensed',
        'permission': 'approved-for-commercial-use',
        'description': f'{clip["rights"]["licenseName"]} ({clip["rights"]["evidenceUrl"]})',
    })
    person = next(person for person in load(data / 'people.json')['people'] if person['id'] == clip['personId'])
    shot['visibleObjects'] = [{
        'id': args.object_id, 'name': person['name'], 'personId': person['id'],
        'bbox': dict(zip('xywh', args.bbox)),
    }]
    shot['personPresentation'] = {'objectId': args.object_id}
    board_file.write_text(json.dumps(board, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def edit_project(root, args):
    sources = root / 'data/demo'
    names = args.documents if args.command == 'edit' else ['storyboard']
    originals = {path.name: path.read_bytes() for path in sources.glob('*.json')}
    with tempfile.TemporaryDirectory(prefix='people-clips-', dir=sources) as scratch:
        staged = Path(scratch)
        for directory in ('schemas', 'public'):
            (staged / directory).symlink_to(root / directory, target_is_directory=True)
        data = staged / 'data/demo'
        data.mkdir(parents=True)
        for name, value in originals.items():
            (data / name).write_bytes(value)
        paths = [data / f'{name}.json' for name in dict.fromkeys(names)]
        if args.command == 'select-clip':
            select_clip(data, args)
        else:
            editor = os.getenv('VISUAL') or os.getenv('EDITOR') or 'nano'
            subprocess.run([*shlex.split(editor), *(str(path) for path in paths)], check=True)
        errors, warnings = validate_project(staged)
        for warning in warnings:
            print(f'WARNING: {warning}')
        if errors:
            raise ValueError('\n'.join(errors))
        if any((sources / name).read_bytes() != previous for name, previous in originals.items()):
            raise ValueError('Project files changed while editing. Reopen with the latest data.')
        for path in paths:
            if path.read_bytes() != originals.get(path.name):
                target = sources / path.name
                if target.exists():
                    shutil.copymode(target, path)
                path.replace(target)
                print(f'Saved {target}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('catalog', help='List people, roles, candidates, approved clips and shots')
    edit = commands.add_parser('edit', help='Open staged JSON in VISUAL or EDITOR and validate before saving')
    edit.add_argument('documents', choices=DOCUMENTS, nargs='+')
    select = commands.add_parser('select-clip', help='Assign an approved speaking clip and mark its speaker')
    select.add_argument('shot')
    select.add_argument('clip')
    select.add_argument('--object-id', required=True)
    select.add_argument('--bbox', required=True, nargs=4, type=float, metavar=('X', 'Y', 'W', 'H'))
    args = parser.parse_args()
    try:
        root = args.root.resolve()
        if args.command == 'catalog':
            print_catalog(root / 'data/demo')
        else:
            edit_project(root, args)
    except (OSError, ValueError, KeyError, StopIteration, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'Edit rejected: {exc}\n')


if __name__ == '__main__':
    main()
