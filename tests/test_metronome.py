import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from guitar_practice.metronome import ClickEngine, ClickStream, MetronomeBar
from PySide6.QtMultimedia import QAudioFormat
from PySide6.QtWidgets import QApplication


class EngineTests(unittest.TestCase):
    def test_fractional_tempo_does_not_drift(self):
        engine = ClickEngine(8000)
        engine.configure(137, 4, True)
        samples = engine.render(8000 * 20)
        starts = []
        silence = 8000
        for i, sample in enumerate(samples):
            if abs(sample) > 1e-10:
                if silence > 400:
                    starts.append(i - 1)
                silence = 0
            else:
                silence += 1
        self.assertEqual(len(starts), 46)
        for i, sample in enumerate(starts):
            self.assertLessEqual(abs(sample - i * 8000 * 60 / 137), 1)

    def test_meter_accent_and_live_tempo(self):
        engine = ClickEngine(8000)
        engine.configure(120, 3, True)
        engine.render(1)
        self.assertEqual((engine.beat, engine.frequency), (0, 1760))
        engine.render(4000)
        self.assertEqual((engine.beat, engine.frequency), (1, 1100))
        engine.render(8000)
        self.assertEqual((engine.beat, engine.frequency), (0, 1760))
        before = engine.remaining
        engine.configure(240, 3, False)
        self.assertAlmostEqual(engine.remaining, before / 2)
        engine.render(2001)
        self.assertEqual(engine.frequency, 1100)

    def test_pcm_formats_and_channels(self):
        for kind, width in [(QAudioFormat.SampleFormat.Float, 4), (QAudioFormat.SampleFormat.Int16, 2),
                            (QAudioFormat.SampleFormat.Int32, 4), (QAudioFormat.SampleFormat.UInt8, 1)]:
            fmt = QAudioFormat()
            fmt.setSampleRate(44100)
            fmt.setChannelCount(2)
            fmt.setSampleFormat(kind)
            stream = ClickStream(ClickEngine(), fmt)
            data = stream.readData(100 * width * 2)
            self.assertEqual(len(data), 100 * width * 2)
            self.assertNotEqual(data, bytes(len(data)))


class FakeAudio:
    def __init__(self, parent):
        self.started = False
        self.settings = None
        self.beat = 0

    def start(self, *settings):
        self.started = True
        self.settings = settings

    def configure(self, *settings):
        self.settings = settings

    def current_beat(self):
        return self.beat

    def failed(self):
        return False

    def stop(self):
        self.started = False


class MetronomeUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_controls_and_stop(self):
        bar = MetronomeBar(audio_factory=FakeAudio)
        bar.toggle.click()
        self.assertTrue(bar.running)
        self.assertEqual(bar.beat_label.text(), 'Beat 1 / 4')
        bar.tempo.setValue(140)
        bar.beats.setValue(3)
        bar.accent.setChecked(False)
        bar.volume.setValue(20)
        self.assertEqual(bar.audio.settings, (140, 3, False, .2))
        bar.toggle.click()
        self.assertFalse(bar.running)
        self.assertFalse(bar.timer.isActive())
        self.assertFalse(bar.audio.started)

    def test_playback_survives_tab_switch_and_stops_on_close(self):
        from guitar_practice.app import MainWindow
        with tempfile.TemporaryDirectory() as folder:
            with patch('guitar_practice.app.MetronomeBar', side_effect=lambda: MetronomeBar(audio_factory=FakeAudio)):
                window = MainWindow(Path(folder) / 'shapes.json')
            window.show()
            window.metronome.toggle.click()
            window.tabs.setCurrentIndex(1)
            self.app.processEvents()
            self.assertTrue(window.metronome.isVisible())
            self.assertTrue(window.metronome.audio.started)
            window.tabs.setCurrentIndex(2)
            self.app.processEvents()
            self.assertTrue(window.metronome.isVisible())
            self.assertTrue(window.metronome.audio.started)
            window.tabs.setCurrentIndex(3)
            self.app.processEvents()
            self.assertTrue(window.metronome.isVisible())
            self.assertTrue(window.metronome.audio.started)
            window.tabs.setCurrentIndex(0)
            self.assertTrue(window.metronome.running)
            window.close()
            self.assertFalse(window.metronome.audio.started)

    def test_audio_failure_allows_retry(self):
        bar = MetronomeBar(audio_factory=FakeAudio)
        with patch.object(bar.audio, 'start', side_effect=RuntimeError('No device')):
            bar.toggle.click()
        self.assertFalse(bar.running)
        self.assertEqual(bar.beat_label.text(), 'Audio unavailable')
        bar.toggle.click()
        self.assertTrue(bar.running)
        bar.stop()


if __name__ == '__main__':
    unittest.main()
