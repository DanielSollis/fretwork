"""Level-by-level notation imported from the user's supplied practice PDFs."""
import json
import sys
from dataclasses import dataclass
from pathlib import Path

ASSET_ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent)) / 'assets' / 'practices'


@dataclass(frozen=True)
class ImportedExercise:
    key: str
    library: str
    technique: str
    title: str
    level_number: int
    bpm: int
    images: tuple
    source: str
    source_name: str
    source_pages: tuple
    author: str = 'Bradley Hall'
    beats: int = 0

    @property
    def level(self):
        return f'Level {self.level_number}' if self.level_number else 'Standard'


def load_imported_exercises():
    data = json.loads((ASSET_ROOT / 'manifest.json').read_text(encoding='utf-8'))
    return tuple(ImportedExercise(
        key=e['key'], library=e['library'], technique=e['technique'], title=e['title'],
        level_number=e['level'], bpm=e['bpm'], images=tuple(e['images']),
        source=e['source'], source_name=e['source_name'],
        source_pages=tuple(dict.fromkeys(clip['page'] for clip in e['clips']))) for e in data)


IMPORTED_EXERCISES = load_imported_exercises()
