"""Locally saved root, scale and tuning combinations."""
import json
from pathlib import Path

from guitar_practice.theory import SCALES, TUNINGS


def valid_favorite(item):
    return (isinstance(item, dict) and isinstance(item.get('name'), str)
            and bool(item['name'].strip()) and type(item.get('root')) is int
            and 0 <= item['root'] < 12 and isinstance(item.get('scale'), str)
            and item['scale'] in SCALES and isinstance(item.get('tuning'), str)
            and item['tuning'] in TUNINGS)


class ScaleFavorites:
    def __init__(self, path):
        self.path = Path(path)
        self.items = []
        self.load_error = ''
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(data, list):
                raise ValueError('Unsupported saved scale format.')
            self.items = [{key: item[key] for key in ('name', 'root', 'scale', 'tuning')}
                          for item in data if valid_favorite(item)]
        except FileNotFoundError:
            pass
        except (ValueError, OSError) as exc:
            self.load_error = 'Could not read saved scales: ' + str(exc)

    def persist(self, items):
        if not all(valid_favorite(item) for item in items):
            raise ValueError('Choose a valid root, scale and tuning before saving.')
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(self.path)
        self.items = items

    def add(self, name, root, scale, tuning):
        self.persist(self.items + [{'name': name.strip(), 'root': root, 'scale': scale, 'tuning': tuning}])

    def remove(self, index):
        if 0 <= index < len(self.items):
            self.persist(self.items[:index] + self.items[index + 1:])
