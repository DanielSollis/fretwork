import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from guitar_practice.theory import SCALES, STANDARD, TUNINGS
from guitar_practice.scale_tools import common_scale_boxes


class ScaleToolsTests(unittest.TestCase):
    def test_minor_pentatonic_home_box_and_relative_major(self):
        expected = frozenset((s, f) for s, frets in enumerate(
            ((5, 8), (5, 7), (5, 7), (5, 7), (5, 8), (5, 8))) for f in frets)
        self.assertEqual(common_scale_boxes(9, 'Minor pentatonic')[0].positions, expected)
        self.assertEqual(common_scale_boxes(0, 'Major pentatonic')[0].positions, expected)
        blues = common_scale_boxes(9, 'Blues')[0].positions
        self.assertTrue(expected < blues)
        self.assertIn((1, 6), blues)  # E-flat, the blue note on the A string.

    def test_every_box_in_every_key_is_in_scale_and_fits_the_neck(self):
        for tuning in (STANDARD, tuple(p - 1 for p in STANDARD), list(TUNINGS.values())[1]):
            for root in range(12):
                for name, (intervals, _) in SCALES.items():
                    boxes = common_scale_boxes(root, name, tuning)
                    expected = 5 if name in ('Minor pentatonic', 'Major pentatonic', 'Blues') else len(intervals) if len(intervals) in (7, 8) else 0
                    self.assertEqual(len(boxes), expected)
                    for box in boxes:
                        self.assertEqual({s for s, _ in box.positions}, set(range(6)))
                        for s, f in box.positions:
                            self.assertTrue(0 <= f <= 24, (name, root, box.label, f))
                            self.assertIn((tuning[s] + f - root) % 12, intervals)
                        if len(intervals) in (7, 8):
                            self.assertEqual([sum(s == string for s, _ in box.positions) for string in range(6)], [3 if len(intervals) == 7 else 4] * 6)
        drop_d = common_scale_boxes(9, 'Minor pentatonic', list(TUNINGS.values())[1])[0]
        self.assertEqual({f for s, f in drop_d.positions if s == 0}, {7, 10})
        self.assertEqual(common_scale_boxes(9, 'Minor pentatonic', list(TUNINGS.values())[3]), ())

    def test_diminished_variants_have_alternating_steps(self):
        for scale, steps in (('Diminished (whole–half)', [2, 1] * 4), ('Diminished (half–whole)', [1, 2] * 4)):
            intervals, degrees = SCALES[scale]
            self.assertEqual(len(degrees), 8)
            self.assertEqual([b - a for a, b in zip(intervals, intervals[1:] + (12,))], steps)



class ScaleToolsUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_highlight_arrow_controls(self):
        from guitar_practice.app import ScaleExplorer
        page = ScaleExplorer()
        page.root_select.setCurrentIndex(9)
        page.scale_select.setCurrentText('Minor pentatonic')
        page.highlight_boxes.setChecked(True)
        self.assertEqual(len(page.board.highlighted), 12)
        self.assertEqual(len(page.boxes), 5)
        self.assertEqual(page.box_name.text(), 'Box 1')
        first = page.board.highlighted
        page.next_box.click()
        self.assertEqual(page.box_name.text(), 'Box 2')
        self.assertNotEqual(page.board.highlighted, first)
        page.previous_box.click()
        self.assertEqual(page.board.highlighted, first)
        page.previous_box.click()
        self.assertEqual(page.box_name.text(), 'Box 5')
        page.next_box.click()
        self.assertEqual(page.box_name.text(), 'Box 1')
        page.board.grab()
        page.tuning_select.setCurrentIndex(1)
        self.assertTrue(page.highlight_boxes.isEnabled())
        self.assertTrue(page.board.highlighted)
        self.assertEqual({f for s, f in page.board.highlighted if s == 0}, {7, 10})
        page.tuning_select.setCurrentIndex(3)
        self.assertFalse(page.highlight_boxes.isEnabled())
        self.assertFalse(page.previous_box.isEnabled())
        self.assertFalse(page.next_box.isEnabled())
        self.assertFalse(page.board.highlighted)
        page.tuning_select.setCurrentIndex(0)
        self.assertTrue(page.board.highlighted)
        page.scale_select.setCurrentText('Chromatic')
        self.assertFalse(page.board.highlighted)
        page.close()
