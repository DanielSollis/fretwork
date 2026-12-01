import json
import os
import tempfile
import unittest
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import Signal, QUrl
from PySide6.QtWidgets import QApplication, QWidget
from guitar_practice.songs import SongLibrary, SongsPage, normalize_song_url, parse_page_title, EXAMPLE_URL


class SongLibraryTests(unittest.TestCase):
    def test_browser_session_cookie_survives_application_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            probe = Path(__file__).with_name('song_profile_probe.py')
            for mode in ('write', 'read'):
                result = subprocess.run([sys.executable, str(probe), folder, mode],
                                        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'},
                                        capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_track_suffix_url_is_preserved_when_saved_and_reopened(self):
        url = 'https://www.songsterr.com/a/wsa/black-sabbath-paranoid-solo-tab-s296t1'
        self.assertEqual(normalize_song_url(url), (296, url))
        self.assertEqual(normalize_song_url(url + '/?source=share'), (296, url))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'songs.json'
            SongLibrary(path).add(url)
            song = SongLibrary(path).songs[0]
            self.assertEqual(song['url'], url)
            self.assertEqual(song['title'], 'Black Sabbath Paranoid Solo')

    def test_urls_are_normalized_and_non_song_urls_rejected(self):
        self.assertEqual(normalize_song_url(EXAMPLE_URL + '?t=2#track'), (49528, EXAMPLE_URL))
        self.assertEqual(normalize_song_url('http://songsterr.com/a/wsa/opeth-grand-conjuration-tab-s49528/'), (49528, EXAMPLE_URL))
        for value in ('https://songsterr.com.evil.test/a/wsa/x-s123', 'https://evil.test/a/wsa/x-s123',
                      'file:///a/wsa/x-s123', 'javascript:alert(1)', 'https://songsterr.com/search',
                      'https://user:secret@songsterr.com/a/wsa/x-s123', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_song_url(value)

    def test_library_persistence_duplicates_and_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'songs.json'
            store = SongLibrary(path)
            self.assertEqual(store.add(EXAMPLE_URL), 0)
            self.assertEqual(store.add(EXAMPLE_URL + '?t=1'), 0)
            self.assertEqual(len(store.songs), 1)
            store.update_metadata(49528, 'Grand Conjuration', 'Opeth')
            reopened = SongLibrary(path)
            self.assertEqual(reopened.songs[0]['title'], 'Grand Conjuration')
            self.assertEqual(reopened.songs[0]['artist'], 'Opeth')
            with patch('pathlib.Path.replace', side_effect=OSError('Disk unavailable')):
                with self.assertRaises(OSError):
                    reopened.remove(0)
            self.assertEqual(len(SongLibrary(path).songs), 1)
            reopened.remove(0)
            self.assertEqual(SongLibrary(path).songs, [])

    def test_invalid_records_and_page_titles(self):
        self.assertEqual(parse_page_title('Grand Conjuration Tab by Opeth | Songsterr Tabs with Rhythm'), ('Grand Conjuration', 'Opeth'))
        self.assertIsNone(parse_page_title('Just a moment...'))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'songs.json'
            path.write_text(json.dumps({'version': 1, 'songs': [{'url': None}, {'url': 'file:///bad'}, {'url': EXAMPLE_URL}]}))
            self.assertEqual(len(SongLibrary(path).songs), 1)


class FakeViewer(QWidget):
    loadStarted = Signal()
    loadFinished = Signal(bool)
    titleChanged = Signal(str)
    urlChanged = Signal(QUrl)

    def __init__(self, folder, parent):
        super().__init__(parent)
        self.current_url = QUrl()
        self.zoom = 1
        self.muted = False

    def setUrl(self, url):
        self.current_url = url
        self.loadStarted.emit()
        self.urlChanged.emit(url)

    def setZoomFactor(self, zoom):
        self.zoom = zoom

    def title(self):
        return ''

    def url(self):
        return self.current_url

    def reload(self):
        self.loadStarted.emit()

    def stop(self):
        pass

    def page(self):
        return self

    def setAudioMuted(self, muted):
        self.muted = muted


class SongsUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_band_groups_sort_titles_and_keep_selection_and_removal_correct(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'songs.json'
            library = SongLibrary(path)
            library.add(EXAMPLE_URL, 'Grand Conjuration', 'Opeth')
            library.add('https://www.songsterr.com/a/wsa/paranoid-tab-s296t1', 'Paranoid', 'Black Sabbath')
            library.add('https://www.songsterr.com/a/wsa/iron-man-tab-s297', 'Iron Man', 'Black Sabbath')
            page = SongsPage(path, FakeViewer)
            bands = [page.song_list.topLevelItem(i) for i in range(page.song_list.topLevelItemCount())]
            self.assertEqual([band.text(0) for band in bands], ['Black Sabbath', 'Opeth'])
            self.assertEqual([bands[0].child(i).text(0) for i in range(bands[0].childCount())], ['Iron Man', 'Paranoid'])
            self.assertTrue(all(not band.isExpanded() for band in bands))
            self.assertEqual(page.selected_song_index(), -1)
            page.toggle_band(bands[0], 0)
            self.assertTrue(bands[0].isExpanded())
            page.song_list.setCurrentItem(bands[0].child(1))
            page.activate()
            self.assertTrue(page.viewer.url().toString().endswith('s296t1'))
            page.refresh_list(page.selected_song_index())
            self.assertTrue(page.song_list.topLevelItem(0).isExpanded())
            self.assertFalse(page.song_list.topLevelItem(1).isExpanded())
            page.toggle_band(page.song_list.topLevelItem(0), 0)
            page.refresh_list(page.selected_song_index())
            self.assertFalse(page.song_list.topLevelItem(0).isExpanded())
            self.assertTrue(page.viewer.url().toString().endswith('s296t1'))
            page.toggle_band(page.song_list.topLevelItem(0), 0)
            page.song_list.setCurrentItem(page.song_list.topLevelItem(0).child(1))
            page.remove_song()
            self.assertEqual([song['id'] for song in SongLibrary(path).songs], [49528, 297])
            page.shutdown()

    def test_add_viewer_load_failure_and_remove(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'songs.json'
            page = SongsPage(path, FakeViewer)
            page.url_input.setText(EXAMPLE_URL)
            page.add_button.click()
            self.assertEqual(len(page.library.songs), 1)
            self.assertTrue(page.song_list.topLevelItem(0).isExpanded())
            self.assertIsNone(page.viewer)  # No background network loads before activation.
            page.activate()
            self.assertEqual(page.viewer.current_url.toString(), EXAMPLE_URL)
            page.viewer.loadFinished.emit(True)
            page.viewer.titleChanged.emit('Grand Conjuration Tab by Opeth | Songsterr Tabs with Rhythm')
            self.assertEqual(SongLibrary(path).songs[0]['artist'], 'Opeth')
            page.viewer.loadFinished.emit(False)
            self.assertIn('Your song is saved', page.status.text())
            page.zoom.setCurrentText('125%')
            self.assertEqual(page.viewer.zoom, 1.25)
            page.viewer.loadFinished.emit(True)
            self.assertIn('Online tab', page.status.text())
            page.remove_button.click()
            self.assertEqual(page.library.songs, [])
            self.assertFalse(page.remove_button.isEnabled())
            page.shutdown()

    def test_songs_tab_preserves_metronome_and_saved_list(self):
        from guitar_practice.app import MainWindow
        from test_metronome import FakeAudio
        from guitar_practice.metronome import MetronomeBar
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'shapes.json'
            with patch('guitar_practice.app.MetronomeBar', side_effect=lambda: MetronomeBar(audio_factory=FakeAudio)):
                window = MainWindow(path)
            window.songs.viewer_factory = FakeViewer
            window.songs.url_input.setText(EXAMPLE_URL)
            window.songs.add_button.click()
            window.show()
            window.metronome.toggle.click()
            window.tabs.setCurrentIndex(4)
            self.app.processEvents()
            self.assertEqual(window.tabs.tabText(4), 'Songs')
            self.assertTrue(window.metronome.isVisible())
            self.assertTrue(window.metronome.running)
            self.assertEqual(window.songs.viewer.current_url.toString(), EXAMPLE_URL)
            window.close()
            self.assertTrue(window.songs.viewer.muted)
            reopened = MainWindow(path)
            self.assertEqual(len(reopened.songs.library.songs), 1)
            self.assertIsNone(reopened.songs.viewer)
            reopened.close()
