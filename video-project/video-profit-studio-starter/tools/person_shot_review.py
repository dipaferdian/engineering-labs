"""Select person shots that require editorial review of the rendered MP4."""
import json
from pathlib import Path

BASE_CHECKS = ('identity', 'relevanceAndContext', 'visualComposition', 'usageRights')


def person_shots(storyboard_path, clips_path=None):
    board = json.loads(Path(storyboard_path).read_text(encoding='utf-8'))
    clips_path = Path(clips_path) if clips_path else Path(storyboard_path).with_name('clips.json')
    clips = json.loads(clips_path.read_text(encoding='utf-8'))['clips'] if clips_path.exists() else []
    by_id = {clip['id']: clip for clip in clips}
    for shot in board['shots']:
        people = sorted({obj['personId'] for obj in shot.get('visibleObjects', []) if 'personId' in obj})
        clip_id = shot.get('clipId')
        if not people and not clip_id:
            continue
        clip = by_id[clip_id] if clip_id else None
        quote = clip['quote'] if clip and clip['clipMode'] == 'quoted' else None
        checks = list(BASE_CHECKS)
        if clip:
            checks.append('audioSynchronization')
        if quote:
            checks.append('subtitleAccuracy')
        yield shot, people, clip, quote, checks
