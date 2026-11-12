import hashlib
import json
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from guitar_practice.imported_exercises import ASSET_ROOT, IMPORTED_EXERCISES
from guitar_practice.exercises import ExerciseProgress


class ImportedContentTests(unittest.TestCase):
    def test_unique_sources_complete_levels_and_readable_assets(self):
        from PySide6.QtGui import QImage
        manifest = json.loads((ASSET_ROOT / 'manifest.json').read_text())
        self.assertEqual(len(IMPORTED_EXERCISES), 45)
        self.assertEqual(len({e.key for e in IMPORTED_EXERCISES}), 45)
        self.assertEqual(len({e.source for e in IMPORTED_EXERCISES}), 6)
        counts = Counter((e.library, e.technique) for e in IMPORTED_EXERCISES)
        self.assertEqual(set(counts.values()), {5, 10})
        for library, technique in counts:
            expected = 10 if library == '10 Levels' else 5
            self.assertEqual([e.level_number for e in IMPORTED_EXERCISES if e.library == library and e.technique == technique], list(range(1, expected + 1)))
        for entry in manifest:
            source = ASSET_ROOT / entry['source']
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), entry['source_sha256'])
            self.assertEqual(len(entry['images']), len(entry['clips']))
            for image_name, clip in zip(entry['images'], entry['clips']):
                image = QImage(str(ASSET_ROOT / image_name))
                self.assertFalse(image.isNull(), image_name)
                self.assertEqual(image.width(), 1656)
                self.assertGreater(image.height(), 30)
                left, top, right, bottom = clip['box']
                self.assertTrue(0 <= left < right <= 595)
                self.assertTrue(0 <= top < bottom <= 842)


class ImportedUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_level_filter_multipage_notation_and_independent_progress(self):
        from guitar_practice.app import MainWindow
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'shapes.json'
            window = MainWindow(path)
            window.show()
            window.tabs.setCurrentIndex(3)
            self.app.processEvents()
            page = window.exercises
            self.assertEqual(page.library.currentText(), '10 Levels')
            self.assertEqual(page.exercise_select.count(), 10)
            page.level_select.setCurrentText('Level 10')
            self.assertEqual(page.exercise_select.count(), 1)
            self.assertEqual(page.tab.exercise.level_number, 10)
            self.assertGreater(len(page.tab.images), 1)
            self.app.processEvents()
            self.assertGreater(page.tab.height(), 335)
            page.save_achieved_tempo(83)
            first_key = page.tab.exercise.key
            window.metronome.beats.setValue(6)
            page.load_tempo_button.click()
            self.assertEqual(window.metronome.beats.value(), 6)
            self.assertEqual(window.metronome.tempo.value(), 83)
            page.library.setCurrentText('1 Min Workout')
            self.assertEqual(page.exercise_select.count(), 5)
            page.level_select.setCurrentText('Level 1')
            page.save_achieved_tempo(91)
            second_key = page.tab.exercise.key
            self.assertNotEqual(first_key, second_key)
            for library in ('10 Levels', '1 Min Workout'):
                page.library.setCurrentText(library)
                page.level_select.setCurrentIndex(0)
                for technique in ('Alternate picking', 'Sweep picking', 'Tapping'):
                    page.technique.setCurrentText(technique)
                    for index in range(page.exercise_select.count()):
                        page.exercise_select.setCurrentIndex(index)
                        self.app.processEvents()
                        self.assertTrue(page.tab.images)
                        self.assertFalse(page.tab.images[0].isNull())
            self.assertTrue(window.metronome.isVisible())
            progress = ExerciseProgress(page.progress.path)
            self.assertEqual(progress.tempos[first_key], 83)
            self.assertEqual(progress.tempos[second_key], 91)
            window.close()
