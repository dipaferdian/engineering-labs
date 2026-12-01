"""Keep the original illustrative test inputs independent of the editable demo."""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / 'tests/fixtures/illustrative-demo'


def copy_demo_project(root):
    shutil.copytree(DEMO, root / 'data/demo')
    shutil.copytree(ROOT / 'schemas', root / 'schemas')
    shutil.copytree(ROOT / 'public/placeholders', root / 'public/placeholders')
