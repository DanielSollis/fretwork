import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from guitar_practice.scale_chords import CHORD_TYPES, chord_degree, chord_voicings, finger_count, scale_chord_choices
from guitar_practice.theory import STANDARD, TUNINGS, SCALES, sounding_notes


class ScaleChordTests(unittest.TestCase):
    def test_chord_choices_fit_each_scale_in_every_key(self):
        for root in range(12):
            for scale, (intervals, _) in SCALES.items():
                choices = dict(scale_chord_choices(root, scale))
                self.assertTrue(choices)
                pitches = {(root + n) % 12 for n in intervals}
                for chord_root, types in choices.items():
                    for quality in types:
                        self.assertTrue({(chord_root + n) % 12 for n in CHORD_TYPES[quality][1]} <= pitches)
        self.assertIn('Minor', dict(scale_chord_choices(0, 'Major (Ionian)'))[2])
        self.assertNotIn('Major', dict(scale_chord_choices(0, 'Major (Ionian)'))[2])
        self.assertNotIn('Major', dict(scale_chord_choices(9, 'Natural minor (Aeolian)'))[4])
        self.assertIn('Major', dict(scale_chord_choices(9, 'Harmonic minor'))[4])

    def test_phrygian_dominant_harmonization_and_degree_labels(self):
        expected = [
            (4, ('Major', 'Dominant 7'), ('I', 'I7')),
            (5, ('Major', 'Major 7'), ('♭II', '♭IImaj7')),
            (8, ('Diminished', 'Diminished 7'), ('iii°', 'iii°7')),
            (9, ('Minor', 'Minor major 7'), ('iv', 'iv(maj7)')),
            (11, ('Diminished', 'Half-diminished 7'), ('v°', 'vø7')),
            (0, ('Augmented', 'Augmented major 7'), ('♭VI+', '♭VImaj7♯5')),
            (2, ('Minor', 'Minor 7'), ('♭vii', '♭vii7')),
        ]
        self.assertEqual(scale_chord_choices(4, 'Phrygian dominant'),
                         tuple((root, types) for root, types, _ in expected))
        for root, types, labels in expected:
            self.assertEqual(tuple(chord_degree(4, 'Phrygian dominant', root, quality)
                                   for quality in types), labels)

    def test_seven_note_scales_use_stacked_thirds_in_every_key(self):
        for scale, (steps, _) in SCALES.items():
            if len(steps) != 7:
                continue
            for tonic in range(12):
                choices = scale_chord_choices(tonic, scale)
                self.assertEqual(len(choices), 7)
                for index, (root, qualities) in enumerate(choices):
                    self.assertEqual(len(qualities), 2)
                    for size, quality in zip((3, 4), qualities):
                        expected = {(tonic + steps[(index + offset) % 7]) % 12
                                    for offset in range(0, size * 2, 2)}
                        self.assertEqual({(root + n) % 12 for n in CHORD_TYPES[quality][1]}, expected)

    def test_voicings_use_exact_chord_notes_in_each_tuning(self):
        for tuning in TUNINGS.values():
            for root in (0, 2, 9):
                for quality, (_, intervals) in CHORD_TYPES.items():
                    with self.subTest(tuning=tuning, root=root, quality=quality):
                        shapes = chord_voicings(root, quality, tuple(tuning))
                        self.assertTrue(shapes)
                        for frets in shapes:
                            self.assertEqual({n % 12 for n in sounding_notes(frets, tuning)}, {(root + n) % 12 for n in intervals})
                            self.assertTrue(all(-1 <= fret <= 15 for fret in frets))
                            positive = [fret for fret in frets if fret > 0]
                            self.assertLessEqual(max(positive, default=0) - min(positive, default=0), 3)
                            self.assertLessEqual(finger_count(frets), 4)

    def test_familiar_open_shapes_and_drop_d_root(self):
        self.assertEqual(chord_voicings(0, 'Major', STANDARD)[0], (-1, 3, 2, 0, 1, 0))
        self.assertEqual(chord_voicings(9, 'Minor', STANDARD)[0], (-1, 0, 2, 2, 1, 0))
        drop = list(TUNINGS.values())[1]
        self.assertEqual(chord_voicings(2, 'Minor', drop)[0], (0, 0, 0, 2, 3, 1))
        shape = chord_voicings(2, 'Major', drop)[0]
        self.assertEqual(min(sounding_notes(shape, drop)) % 12, 2)


class ScaleChordUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_filtered_chords_shapes_and_mutually_exclusive_highlights(self):
        from guitar_practice.app import ScaleExplorer
        with tempfile.TemporaryDirectory() as folder:
            page = ScaleExplorer(Path(folder) / 'scales.json')
            page.show_chord.setChecked(True)
            self.assertEqual(page.board.chord_pitches, {0, 4, 7})
            names = [page.chord_select.itemText(i) for i in range(page.chord_select.count())]
            self.assertEqual(names, ['I · C', 'Imaj7 · Cmaj7', 'ii · Dm', 'ii7 · Dm7',
                                    'iii · Em', 'iii7 · Em7', 'IV · F', 'IVmaj7 · Fmaj7',
                                    'V · G', 'V7 · G7', 'vi · Am', 'vi7 · Am7',
                                    'vii° · Bdim', 'viiø7 · Bm7♭5'])
            page.chord_select.setCurrentText('ii · Dm')
            self.assertEqual(page.board.chord_pitches, {2, 5, 9})
            page.tuning_select.setCurrentIndex(1)
            page.chord_view_select.setCurrentIndex(1)
            first = page.board.chord_shape
            page.next_chord_shape.click()
            self.assertNotEqual(first, page.board.chord_shape)
            shape = page.chord_shapes[page.chord_shape_index]
            self.assertEqual(page.board.chord_shape, {(s, f) for s, f in enumerate(shape) if f >= 0})
            page.highlight_boxes.setChecked(True)
            self.assertFalse(page.show_chord.isChecked())
            self.assertTrue(page.board.highlighted)
            self.assertFalse(page.board.chord_pitches)
            page.show_chord.setChecked(True)
            self.assertFalse(page.highlight_boxes.isChecked())
            self.assertFalse(page.board.highlighted)
            self.assertTrue(page.board.chord_pitches)
            page.scale_select.setCurrentText('Whole tone')
            self.assertEqual(page.chord_select.currentText(), 'I+ · Caug')
            self.assertTrue(page.board.chord_pitches <= {0, 2, 4, 6, 8, 10})
            page.board.grab()
            page.show_chord.setChecked(False)
            self.assertFalse(page.board.chord_pitches)
            self.assertFalse(page.next_chord_shape.isEnabled())
            self.assertFalse(page.highlight_boxes.isChecked())
            page.close()
