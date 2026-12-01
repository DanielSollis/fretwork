import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from guitar_practice.scale_favorites import ScaleFavorites
from guitar_practice.theory import TUNINGS


class ScaleFavoritesTests(unittest.TestCase):
    def test_persistence_and_failed_removal_preserve_existing_favorites(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'scales.json'
            favorites = ScaleFavorites(path)
            tuning = list(TUNINGS)[1]
            favorites.add('Lead practice', 9, 'Phrygian dominant', tuning)
            reopened = ScaleFavorites(path)
            self.assertEqual(reopened.items, [{'name': 'Lead practice', 'root': 9,
                'scale': 'Phrygian dominant', 'tuning': tuning}])
            with patch('pathlib.Path.replace', side_effect=OSError('Disk unavailable')):
                with self.assertRaises(OSError):
                    reopened.remove(0)
            self.assertEqual(ScaleFavorites(path).items, reopened.items)
            reopened.remove(0)
            self.assertEqual(ScaleFavorites(path).items, [])

    def test_invalid_records_are_not_loaded(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'scales.json'
            good = {'name': 'Minor', 'root': 9, 'scale': 'Minor pentatonic', 'tuning': next(iter(TUNINGS))}
            path.write_text(json.dumps([None, good, dict(good, root=True), dict(good, root=12),
                                       dict(good, scale=[]), dict(good, tuning='missing'), dict(good, name=' ')]))
            self.assertEqual(ScaleFavorites(path).items, [good])
            path.write_text('{bad')
            self.assertIn('Could not read', ScaleFavorites(path).load_error)


class ScaleFavoritesUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_save_reopen_recall_and_remove_root_scale_and_tuning(self):
        from guitar_practice.app import MainWindow
        with tempfile.TemporaryDirectory() as folder:
            storage = Path(folder) / 'shapes.json'
            window = MainWindow(storage)
            page = window.scales
            page.root_select.setCurrentIndex(9)
            page.scale_select.setCurrentText('Phrygian dominant')
            page.tuning_select.setCurrentIndex(1)
            tuning = page.tuning_select.currentText()
            with patch('guitar_practice.app.QInputDialog.getText', return_value=('Lead practice', True)):
                page.save_scale_button.click()
            self.assertEqual(page.favorites.path, Path(folder) / 'scales.json')
            self.assertEqual(page.saved_scales.count(), 1)
            window.close()
            reopened = MainWindow(storage)
            page = reopened.scales
            self.assertEqual(page.root_select.currentIndex(), 0)
            page.saved_scales.setCurrentRow(0)
            page.load_scale_button.click()
            self.assertEqual(page.board.root, 9)
            self.assertEqual(page.board.scale, 'Phrygian dominant')
            self.assertEqual(page.board.tuning, TUNINGS[tuning])
            self.assertEqual(page.scale_title.text(), 'A Phrygian dominant')
            self.assertEqual(reopened.tuning.currentIndex(), 0)  # Chord settings are independent.
            page.remove_scale_button.click()
            self.assertFalse(page.load_scale_button.isEnabled())
            self.assertFalse(page.remove_scale_button.isEnabled())
            self.assertFalse(ScaleFavorites(Path(folder) / 'scales.json').items)
            reopened.close()

    def test_cancel_and_failed_save_do_not_add_favorites(self):
        from guitar_practice.app import ScaleExplorer
        with tempfile.TemporaryDirectory() as folder:
            page = ScaleExplorer(Path(folder) / 'scales.json')
            with patch('guitar_practice.app.QInputDialog.getText', return_value=('Unused', False)):
                page.save_scale_button.click()
            self.assertFalse(page.favorites.items)
            with patch('guitar_practice.app.QInputDialog.getText', return_value=('Practice', True)), \
                 patch('pathlib.Path.replace', side_effect=OSError('Disk unavailable')):
                page.save_scale_button.click()
            self.assertFalse(page.favorites.items)
            self.assertIn('Could not save', page.favorite_status.text())
            page.close()
