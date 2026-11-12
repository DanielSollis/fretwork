import os
import tempfile
import unittest
from pathlib import Path
import json
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from guitar_practice.exercises import EXERCISES, ExerciseProgress
from guitar_practice.theory import STANDARD


class ExerciseContentTests(unittest.TestCase):
    def test_drills_have_complete_bars_and_valid_positions(self):
        techniques = {'Alternate picking', 'Sweep picking', 'Tapping', 'Hybrid picking'}
        self.assertEqual({e.technique for e in EXERCISES}, techniques)
        for technique in techniques:
            self.assertEqual(sum(e.technique == technique for e in EXERCISES), 3)
        for exercise in EXERCISES:
            with self.subTest(exercise=exercise.title):
                self.assertEqual(len(exercise.steps) % (4 * exercise.subdivision), 0)
                for step in exercise.steps:
                    if step.action == 'R':
                        self.assertIsNone(step.fret)
                        self.assertIsNone(step.string)
                    else:
                        self.assertIn(step.string, range(1, 7))
                        self.assertIn(step.fret, range(25))
                if exercise.technique == 'Alternate picking':
                    self.assertEqual([s.action for s in exercise.steps], ['D' if i % 2 == 0 else 'U' for i in range(len(exercise.steps))])
                if exercise.technique == 'Tapping':
                    self.assertEqual([s.action for s in exercise.steps], ['T', 'P', 'H'] * (len(exercise.steps) // 3))
                    for i in range(0, len(exercise.steps), 3):
                        tap, pull, hammer = exercise.steps[i:i + 3]
                        self.assertEqual(tap.string, pull.string)
                        self.assertEqual(pull.string, hammer.string)
                        self.assertGreater(tap.fret, hammer.fret)
                        self.assertGreater(hammer.fret, pull.fret)

    def test_sweep_arpeggios_contain_the_named_chord_tones(self):
        for exercise in EXERCISES:
            if exercise.technique == 'Sweep picking':
                pitches = {(STANDARD[6 - s.string] + s.fret) % 12 for s in exercise.steps if s.string is not None}
                self.assertEqual(pitches, {0, 4, 7} if 'major' in exercise.title else {9, 0, 4})


class ExercisesUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_library_navigation_and_shared_tempo(self):
        from guitar_practice.app import MainWindow, STYLE
        self.app.setStyleSheet(STYLE)
        with tempfile.TemporaryDirectory() as folder:
            window = MainWindow(Path(folder) / 'shapes.json')
            window.show()
            window.tabs.setCurrentIndex(3)
            self.app.processEvents()
            page = window.exercises
            self.assertEqual([page.library.itemText(i) for i in range(page.library.count())], ['10 Levels', '1 Min Workout', 'Standard exercises'])
            for technique in ('Alternate picking', 'Sweep picking', 'Tapping'):
                page.technique.setCurrentText(technique)
                self.assertEqual(page.exercise_select.count(), 10)
                for index in range(10):
                    page.exercise_select.setCurrentIndex(index)
                    self.app.processEvents()
                    exercise = page.tab.exercise
                    self.assertEqual(exercise.technique, technique)
                    self.assertEqual(page.title.text(), exercise.title)
                    page.tab.grab()  # Render every pattern, including rests and triplets.
                    page.tempo_button.click()
                    self.assertEqual(window.metronome.tempo.value(), exercise.bpm)
                    self.assertEqual(window.metronome.beats.value(), 4)
                    self.assertFalse(window.metronome.running)
            self.assertTrue(window.metronome.isVisible())
            window.close()

    def test_standard_exercises_notation_meter_and_progress(self):
        from guitar_practice.app import MainWindow
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'shapes.json'
            window = MainWindow(path)
            page = window.exercises
            page.library.setCurrentText('Standard exercises')
            self.assertEqual(page.exercise_select.count(), 2)
            classic = page.tab.exercise
            self.assertEqual([(s.string, s.fret) for s in classic.steps],
                             [(s, f) for s in range(6, 0, -1) for f in (1, 2, 3, 4)]
                             + [(s, f) for s in range(1, 7) for f in (4, 3, 2, 1)])
            self.assertEqual([s.action for s in classic.steps], ['D', 'U'] * 24)
            page.tab.grab()
            page.save_achieved_tempo(91)
            page.exercise_select.setCurrentIndex(1)
            self.assertEqual(page.tab.exercise.author, 'Ben Eller')
            self.assertEqual(len(page.tab.images), 3)
            self.assertTrue(all(not image.isNull() for image in page.tab.images))
            page.tempo_button.click()
            self.assertEqual(window.metronome.tempo.value(), 75)
            self.assertEqual(window.metronome.beats.value(), 5)
            page.save_achieved_tempo(82)
            window.close()
            reopened = MainWindow(path)
            self.assertEqual(reopened.exercises.progress.tempos[classic.key], 91)
            self.assertEqual(reopened.exercises.progress.tempos['ben_eller_punisher'], 82)
            reopened.close()

    def test_save_capture_and_reopen_each_exercise_progress(self):
        from guitar_practice.app import MainWindow
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'shapes.json'
            window = MainWindow(path)
            page = window.exercises
            self.assertFalse(page.load_tempo_button.isEnabled())
            first_key = page.tab.exercise.key
            page.achieved_tempo.setValue(92)
            page.save_tempo_button.click()
            self.assertEqual(page.progress.tempos[first_key], 92)
            self.assertIn('92 BPM achieved', page.exercise_select.currentText())
            page.technique.setCurrentText('Tapping')
            second_key = page.tab.exercise.key
            self.assertNotIn(second_key, page.progress.tempos)
            window.metronome.tempo.setValue(113)
            page.capture_tempo_button.click()
            self.assertEqual(page.progress.tempos[second_key], 113)
            self.assertEqual(page.achieved_tempo.value(), 113)
            self.assertFalse(window.metronome.running)
            window.close()
            reopened = MainWindow(path)
            page = reopened.exercises
            self.assertEqual(page.achieved_tempo.value(), 92)
            self.assertTrue(page.load_tempo_button.isEnabled())
            page.technique.setCurrentText('Tapping')
            self.assertEqual(page.achieved_tempo.value(), 113)
            page.load_tempo_button.click()
            self.assertEqual(reopened.metronome.tempo.value(), 113)
            self.assertEqual(reopened.metronome.beats.value(), 4)
            self.assertFalse(reopened.metronome.running)
            with patch('pathlib.Path.replace', side_effect=OSError('Disk unavailable')):
                page.achieved_tempo.setValue(125)
                page.save_tempo_button.click()
            self.assertIn('Could not save tempo', page.progress_status.text())
            self.assertEqual(page.progress.tempos[second_key], 113)
            self.assertEqual(ExerciseProgress(page.progress.path).tempos[second_key], 113)
            reopened.close()


class ProgressStorageTests(unittest.TestCase):
    def test_invalid_data_and_bounds(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'exercise_progress.json'
            path.write_text('broken json')
            self.assertEqual(ExerciseProgress(path).tempos, {})
            path.write_text(json.dumps({'version': 1, 'tempos': {
                EXERCISES[0].key: True, EXERCISES[1].key: 999, EXERCISES[2].key: 84,
                'unknown': 120}}))
            progress = ExerciseProgress(path)
            self.assertEqual(progress.tempos, {EXERCISES[2].key: 84})
            for bpm in (0, 29, 301, True):
                with self.assertRaises(ValueError):
                    progress.save(EXERCISES[0].key, bpm)
