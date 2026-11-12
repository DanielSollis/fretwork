import io
import os
import tempfile
import unittest
import wave
from itertools import combinations
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from guitar_practice.theory import analyze, sounding_notes, PRESETS, TUNINGS, STANDARD, interval_name, scale_positions, SCALES


class TheoryTests(unittest.TestCase):
    def test_standard_shapes(self):
        for name, frets in PRESETS.items():
            with self.subTest(name=name):
                expected = {'C major': 'C', 'G major': 'G', 'D major': 'D', 'A minor': 'Am',
                            'E minor': 'Em', 'F major': 'F'}.get(name, name)
                self.assertEqual(analyze(sounding_notes(frets))[0].name(), expected)

    def test_actual_lowest_pitch_is_bass(self):
        # The sixth string is fretted above the open fifth string.
        notes = sounding_notes([12, 0, 2, 2, 2, 0])
        self.assertEqual(analyze(notes)[0].name(), 'A')

    def test_ambiguous_sixth_and_minor_seventh(self):
        names = [c.name() for c in analyze([48, 52, 55, 57])]
        self.assertEqual(names[0], 'C6')
        self.assertIn('Am7/C', names)

    def test_inversion(self):
        self.assertEqual(analyze([40, 48, 55])[0].name(), 'C/E')

    def test_empty_and_single_notes(self):
        self.assertEqual(analyze([]), [])
        for notes in ([60], [60, 72]):
            self.assertEqual(analyze(notes)[0].name(), 'C')
            self.assertEqual(analyze(notes)[0].description, 'Single note')

    def test_every_playable_pitch_set_has_exact_descriptions(self):
        # A six-string guitar can sound at most six distinct pitch classes.
        for size in range(1, 7):
            for pitches in combinations(range(12), size):
                matches = analyze([48 + pitch for pitch in pitches])
                self.assertTrue(matches, pitches)
                for chord in matches:
                    described = {(chord.root + n) % 12 for n in chord.sounding_intervals}
                    self.assertEqual(described, set(pitches), chord.name())
                    self.assertTrue(chord.name())

    def test_unusual_voicings_use_explicit_modifications(self):
        self.assertEqual(analyze([48, 52])[0].name(), 'C(no5)')
        matches = analyze([48, 49, 50, 51, 52, 53])
        self.assertTrue(matches[0].generated)
        self.assertIn('add', matches[0].name())

    def test_omitted_fifth_is_explicit(self):
        self.assertIn('C7(no5)', [c.name() for c in analyze([48, 52, 58])])
        self.assertEqual(analyze([48, 52, 58, 62])[0].name(), 'C9(no5)')

    def test_transposition_all_roots(self):
        for offset in range(12):
            chord = analyze([48 + offset, 52 + offset, 55 + offset])[0]
            self.assertEqual(chord.root, offset)
            self.assertEqual(chord.suffix, '')

    def test_drop_d(self):
        tuning = TUNINGS['Drop D · D A D G B E']
        self.assertEqual(analyze(sounding_notes([0, 0, 0, 2, 3, 2], tuning))[0].name(), 'D')

    def test_diminished_interval(self):
        self.assertEqual(interval_name(9, (0, 3, 6, 9)), '♭♭7')

    def test_scale_positions_and_degrees(self):
        positions = scale_positions(0, 'Major (Ionian)')
        low_e = {fret: degree for string, fret, _, degree in positions if string == 0}
        self.assertEqual(low_e, {0: '3', 1: '4', 3: '5', 5: '6', 7: '7', 8: '1', 10: '2', 12: '3', 13: '4', 15: '5'})
        blues = scale_positions(9, 'Blues')
        self.assertIn((0, 11, 51, '♭5'), blues)
        self.assertIn((0, 5, 45, '1'), blues)
        self.assertNotIn((0, 6, 46, '♭2'), blues)
        drop_d = scale_positions(2, 'Major (Ionian)', TUNINGS['Drop D · D A D G B E'])
        self.assertIn((0, 0, 38, '1'), drop_d)

    def test_every_scale_transposes_and_retains_octaves(self):
        for name in SCALES:
            for root in range(12):
                original = scale_positions(root, name)
                shifted = scale_positions(root + 1, name, tuple(n + 1 for n in STANDARD))
                self.assertEqual([(s, f, m + 1, d) for s, f, m, d in original], shifted)
                for s, f, midi, degree in original:
                    if f <= 3:
                        self.assertIn((s, f + 12, midi + 12, degree), original)


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_interactions_and_persistence(self):
        from guitar_practice.app import MainWindow, STYLE
        from PySide6.QtCore import Qt, QPoint
        from PySide6.QtTest import QTest
        with tempfile.TemporaryDirectory() as folder:
            self.app.setStyleSheet(STYLE)
            path = Path(folder) / 'shapes.json'
            w = MainWindow(path)
            w.show()
            self.app.processEvents()
            layout = w.chord_page.layout()
            self.assertGreaterEqual(layout.itemAt(3).geometry().top(), layout.itemAt(2).geometry().bottom())
            self.assertEqual(w.chord_title.text(), 'C')
            w.clear()
            self.assertFalse(w.play_button.isEnabled())
            x0, y0, fw, sh = w.board.geometry_values()
            # High E at fret 3, then toggle it off.
            point = QPoint(round(x0 + 2.5 * fw), round(y0))
            QTest.mouseClick(w.board, Qt.MouseButton.LeftButton, pos=point)
            self.assertEqual(w.board.frets[5], 3)
            QTest.mouseClick(w.board, Qt.MouseButton.LeftButton, pos=point)
            self.assertEqual(w.board.frets[5], -1)
            self.assertEqual(w.board.string_label(5), '×')
            # One status marker per string: × opens it, the note mutes it.
            QTest.mouseClick(w.board, Qt.MouseButton.LeftButton, pos=QPoint(65, round(y0)))
            self.assertEqual(w.board.frets[5], 0)
            self.assertEqual(w.board.string_label(5), 'E')
            QTest.mouseClick(w.board, Qt.MouseButton.LeftButton, pos=QPoint(65, round(y0)))
            self.assertEqual(w.board.frets[5], -1)
            QTest.mouseClick(w.board, Qt.MouseButton.LeftButton, pos=point)
            self.assertEqual(w.board.string_label(5), '')
            w.load_preset(1)
            self.assertEqual(w.chord_title.text(), 'C')
            w.transpose(1)
            self.assertEqual(w.chord_title.text(), 'C♯')
            w.load_preset(1)
            w.transpose(-1)
            self.assertEqual(w.board.frets, list(PRESETS['C major']))
            shape = {'name': 'Practice C', 'frets': list(PRESETS['C major']), 'tuning': next(iter(TUNINGS))}
            self.assertTrue(w.persist([shape]))
            other = MainWindow(path)
            self.assertEqual(other.saved, [shape])
            other.saved_list.setCurrentRow(0)
            other.recall_shape()
            self.assertEqual(other.board.frets, shape['frets'])
            other.remove_shape()
            self.assertEqual(other.saved, [])
            w.close()
            other.close()

    def test_invalid_storage_and_audio(self):
        from guitar_practice.app import MainWindow, make_audio
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'shapes.json'
            path.write_text('[{"name":"bad", "tuning":"bad", "frets":[]}]')
            w = MainWindow(path)
            self.assertEqual(w.saved, [])
            w.close()
        with wave.open(io.BytesIO(make_audio([48, 52, 55])), 'rb') as audio:
            self.assertEqual(audio.getnchannels(), 1)
            self.assertEqual(audio.getframerate(), 22050)
            self.assertGreater(audio.getnframes(), 22050 * 2)

    def test_scale_explorer_controls(self):
        from guitar_practice.app import MainWindow
        with tempfile.TemporaryDirectory() as folder:
            w = MainWindow(Path(folder) / 'shapes.json')
            w.show()
            w.tabs.setCurrentIndex(1)
            self.app.processEvents()
            scales = w.scales
            scales.root_select.setCurrentIndex(9)
            scales.scale_select.setCurrentText('Minor pentatonic')
            self.assertEqual(scales.scale_title.text(), 'A Minor pentatonic')
            self.assertIn('C', scales.scale_notes.text())
            self.assertEqual(scales.formula.text(), 'DEGREES   1   ·   ♭3   ·   4   ·   5   ·   ♭7')
            scales.root_select.setCurrentIndex(1)
            self.assertEqual(scales.root_select.currentIndex(), 1)
            self.assertEqual(scales.root_select.currentText(), 'C♯')
            scales.label_select.setCurrentText('Intervals')
            self.assertEqual(scales.board.labels, 'Intervals')
            scales.tuning_select.setCurrentIndex(1)
            self.assertEqual(scales.board.tuning[0], 38)
            self.assertEqual(w.chord_title.text(), 'C')
            # Both pages remain reachable on a smaller window by scrolling.
            w.resize(1000, 740)
            w.tabs.setCurrentIndex(0)
            self.app.processEvents()
            self.assertLessEqual(w.height(), 740)
            self.assertGreater(w.tabs.widget(0).verticalScrollBar().maximum(), 0)
            w.close()


if __name__ == '__main__':
    unittest.main()
