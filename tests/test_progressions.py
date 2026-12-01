import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from guitar_practice.progressions import PROGRESSIONS, progression_chords
from guitar_practice.theory import sounding_notes, STANDARD


class ProgressionTests(unittest.TestCase):
    def test_named_progressions_and_major_dominant_in_minor(self):
        self.assertEqual([c.name for c in progression_chords(0, 'Major', ('I', 'V', 'vi', 'IV'))], ['C', 'G', 'Am', 'F'])
        self.assertEqual([c.name for c in progression_chords(9, 'Minor', ('i', 'VI', 'III', 'VII'))], ['Am', 'F', 'C', 'G'])
        self.assertEqual([c.name for c in progression_chords(9, 'Minor', ('i', 'iv', 'V'))], ['Am', 'Dm', 'E'])

    def test_all_keys_have_exact_chord_tones_and_playable_shapes(self):
        for root in range(12):
            for mode, patterns in PROGRESSIONS.items():
                for pattern in patterns:
                    for chord in progression_chords(root, mode, pattern):
                        notes = sounding_notes(chord.frets, STANDARD)
                        self.assertEqual({n % 12 for n in notes}, {(chord.root + i) % 12 for i in chord.intervals})
                        self.assertEqual(min(notes) % 12, chord.root)
                        self.assertTrue(all(-1 <= f <= 15 for f in chord.frets))


class ProgressionsUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_select_hear_and_load_chord_with_shared_metronome(self):
        from guitar_practice.app import MainWindow
        with tempfile.TemporaryDirectory() as folder:
            window = MainWindow(Path(folder) / 'shapes.json')
            window.show()
            window.tabs.setCurrentIndex(5)
            self.app.processEvents()
            page = window.progressions
            self.assertEqual(window.tabs.tabText(5), 'Chord progressions')
            self.assertTrue(window.metronome.isVisible())
            self.assertEqual(page.sequence_label.text(), 'C  →  G  →  Am  →  F')
            page.chord_buttons[2].click()
            self.assertEqual(page.board.frets, [-1, 0, 2, 2, 1, 0])
            with patch.object(window, 'play_notes') as play:
                page.hear_button.click()
                play.assert_called_once_with(sounding_notes(page.board.frets))
            window.tuning.setCurrentIndex(1)
            page.load_button.click()
            self.assertEqual(window.tabs.currentIndex(), 0)
            self.assertEqual(window.tuning.currentIndex(), 0)
            self.assertEqual(window.chord_title.text(), 'Am')
            page.root_select.setCurrentIndex(9)
            page.mode_select.setCurrentText('Minor')
            page.progression_select.setCurrentIndex(2)
            self.assertTrue(page.mode_note.isVisibleTo(page))
            self.assertEqual([c.name for c in page.chords], ['Am', 'Dm', 'E'])
            window.close()
