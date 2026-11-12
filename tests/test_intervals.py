import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from guitar_practice.theory import fretboard_interval


class IntervalTests(unittest.TestCase):
    def test_pitch_classes_wrap_upward(self):
        self.assertEqual([fretboard_interval(n) for n in range(12)],
                         ['O', 'm2', 'M2', 'm3', 'M3', '4', 'A4', '5', 'm6', 'M6', 'm7', 'M7'])
        self.assertEqual(fretboard_interval(-5), '5')
        self.assertEqual(fretboard_interval(24), 'O')

    def test_actual_distance_direction_and_compound_intervals(self):
        for distance, expected in [(0, 'O'), (12, '↑P8'), (-12, '↓P8'), (24, '↑P15'),
                                   (16, '↑M10'), (-5, '↓4'), (-27, '↓m17')]:
            self.assertEqual(fretboard_interval(distance, actual=True), expected)


class IntervalUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_click_note_updates_whole_board(self):
        from guitar_practice.app import MainWindow, STYLE
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtTest import QTest
        self.app.setStyleSheet(STYLE)
        with tempfile.TemporaryDirectory() as folder:
            w = MainWindow(Path(folder) / 'shapes.json')
            w.show()
            w.tabs.setCurrentIndex(2)
            self.app.processEvents()
            panel, board = w.intervals, w.intervals.board
            self.assertIsNone(board.reference)
            self.assertEqual(board.label_at(1, 3), 'C')
            x0, y0, fw, sh = board.geometry_values()
            # C3, fifth string, third fret.
            point = QPoint(round(x0 + 2.5 * fw), round(y0 + 4 * sh))
            QTest.mouseClick(board, Qt.MouseButton.LeftButton, pos=point)
            self.assertEqual(board.reference, (1, 3))
            self.assertEqual(board.reference_pitch, 48)
            self.assertIn('C3', panel.reference_label.text())
            self.assertEqual(board.label_at(2, 2), 'M3')  # E3
            self.assertEqual(board.label_at(2, 5), '5')  # G3
            self.assertEqual(board.label_at(4, 1), 'O')  # C4
            panel.mode_select.setCurrentIndex(1)
            self.assertEqual(board.label_at(4, 1), '↑P8')
            self.assertEqual(board.label_at(0, 3), '↓4')  # G2
            # Selecting an open string changes every interval.
            QTest.mouseClick(board, Qt.MouseButton.LeftButton, pos=QPoint(65, round(y0 + 5 * sh)))
            self.assertEqual(board.reference, (0, 0))
            panel.tuning_select.setCurrentIndex(1)
            self.assertEqual(board.reference_pitch, 38)
            self.assertIn('D2', panel.reference_label.text())
            QTest.keyClick(board, Qt.Key.Key_Right)
            self.assertEqual(board.reference, (0, 1))
            self.assertIn('D♯2', panel.reference_label.text())
            QTest.mouseClick(board, Qt.MouseButton.LeftButton, pos=QPoint(10, 10))
            self.assertEqual(board.reference, (0, 1))
            panel.clear_reference()
            self.assertIsNone(board.reference)
            self.assertEqual(board.label_at(0, 0), 'D')
            self.assertTrue(w.metronome.isVisible())
            w.close()
