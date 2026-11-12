"""A continuous PCM metronome, independent of the chord playback channel."""
import math
import struct
import threading

from PySide6.QtCore import QIODevice, QTimer, Qt
from PySide6.QtMultimedia import QtAudio, QAudioFormat, QAudioSink, QMediaDevices
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSpinBox, QCheckBox, QSlider


class ClickEngine:
    """Schedule clicks in audio samples so rounded timer periods cannot drift."""
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.bpm = 100
        self.beats = 4
        self.accent = True
        self.beat = -1
        self.remaining = 0.0
        self.age = sample_rate
        self.frequency = 1100
        self.lock = threading.Lock()

    def configure(self, bpm, beats, accent):
        with self.lock:
            self.remaining *= self.bpm / bpm
            self.bpm, self.beats, self.accent = bpm, beats, accent
            self.beat = self.beat % beats if self.beat >= 0 else -1

    def render(self, frames):
        with self.lock:
            interval = self.sample_rate * 60 / self.bpm
            duration = self.sample_rate * .035
            output = []
            for _ in range(frames):
                if self.remaining <= 0:
                    self.beat = (self.beat + 1) % self.beats
                    self.remaining += interval
                    self.age = 0
                    self.frequency = 1760 if self.accent and self.beat == 0 else 1100
                if self.age < duration:
                    t = self.age / self.sample_rate
                    attack = min(1.0, self.age / (self.sample_rate * .001))
                    value = .7 * attack * math.exp(-t * 140) * math.sin(2 * math.pi * self.frequency * t)
                else:
                    value = 0.0
                output.append(value)
                self.age += 1
                self.remaining -= 1
            return output


class ClickStream(QIODevice):
    def __init__(self, engine, audio_format, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.audio_format = audio_format

    def isSequential(self):
        return True

    def bytesAvailable(self):
        return 16384 + super().bytesAvailable()

    def readData(self, max_size):
        fmt = self.audio_format
        frames = max_size // fmt.bytesPerFrame()
        samples = self.engine.render(frames)
        kind = fmt.sampleFormat()
        channels = fmt.channelCount()
        if kind == QAudioFormat.SampleFormat.Float:
            code, convert = 'f', lambda x: x
        elif kind == QAudioFormat.SampleFormat.Int32:
            code, convert = 'i', lambda x: int(x * 2147483647)
        elif kind == QAudioFormat.SampleFormat.UInt8:
            code, convert = 'B', lambda x: int(128 + x * 127)
        else:
            code, convert = 'h', lambda x: int(x * 32767)
        values = [convert(value) for value in samples for _ in range(channels)]
        return struct.pack('<' + code * len(values), *values)


class AudioMetronome:
    def __init__(self, parent):
        self.parent = parent
        self.sink = None
        self.stream = None
        self.engine = None

    def start(self, bpm, beats, accent, volume):
        device = QMediaDevices.defaultAudioOutput()
        if device.isNull():
            raise RuntimeError('No audio output device found.')
        fmt = device.preferredFormat()
        self.engine = ClickEngine(fmt.sampleRate())
        self.engine.configure(bpm, beats, accent)
        self.stream = ClickStream(self.engine, fmt, self.parent)
        self.stream.open(QIODevice.OpenModeFlag.ReadOnly)
        self.sink = QAudioSink(device, fmt, self.parent)
        self.sink.setBufferSize(fmt.bytesPerFrame() * max(256, fmt.sampleRate() // 40))
        self.sink.setVolume(volume)
        self.sink.start(self.stream)
        if self.sink.error() != QtAudio.Error.NoError:
            self.stop()
            raise RuntimeError('Could not start the audio output.')

    def configure(self, bpm, beats, accent, volume):
        if self.engine:
            self.engine.configure(bpm, beats, accent)
        if self.sink:
            self.sink.setVolume(volume)

    def stop(self):
        if self.sink:
            self.sink.stop()
            self.sink.deleteLater()
            self.sink = None
        if self.stream:
            self.stream.close()
            self.stream.deleteLater()
            self.stream = None
        self.engine = None

    def current_beat(self):
        if not self.engine:
            return -1
        with self.engine.lock:
            return self.engine.beat

    def failed(self):
        return self.sink is not None and self.sink.error() not in (QtAudio.Error.NoError, QtAudio.Error.UnderrunError)


class MetronomeBar(QFrame):
    def __init__(self, parent=None, audio_factory=AudioMetronome):
        super().__init__(parent)
        self.setObjectName('metronome')
        self.audio = audio_factory(self)
        self.running = False
        layout = QHBoxLayout(self)
        layout.setContentsMargins(22, 12, 22, 12)
        layout.setSpacing(12)
        layout.addWidget(QLabel('METRONOME'))
        self.tempo = QSpinBox()
        self.tempo.setRange(30, 300)
        self.tempo.setValue(100)
        self.tempo.setSuffix(' BPM')
        self.tempo.setAccessibleName('Metronome tempo')
        layout.addWidget(self.tempo)
        layout.addWidget(QLabel('Beats'))
        self.beats = QSpinBox()
        self.beats.setRange(1, 12)
        self.beats.setValue(4)
        self.beats.setAccessibleName('Beats per bar')
        layout.addWidget(self.beats)
        self.accent = QCheckBox('Accent first')
        self.accent.setChecked(True)
        layout.addWidget(self.accent)
        self.beat_label = QLabel('Stopped')
        self.beat_label.setMinimumWidth(92)
        self.beat_label.setObjectName('beatIndicator')
        layout.addWidget(self.beat_label)
        layout.addStretch()
        layout.addWidget(QLabel('Volume'))
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(65)
        self.volume.setFixedWidth(85)
        self.volume.setAccessibleName('Metronome volume')
        layout.addWidget(self.volume)
        self.toggle = QPushButton('Start')
        self.toggle.setObjectName('primary')
        self.toggle.setMinimumWidth(80)
        self.toggle.clicked.connect(self.toggle_playback)
        layout.addWidget(self.toggle)
        for control in (self.tempo, self.beats, self.volume):
            control.valueChanged.connect(self.configure)
        self.accent.toggled.connect(self.configure)
        self.timer = QTimer(self)
        self.timer.setInterval(25)
        self.timer.timeout.connect(self.update_beat)

    def configure(self, *_):
        self.audio.configure(self.tempo.value(), self.beats.value(), self.accent.isChecked(), self.volume.value() / 100)

    def toggle_playback(self):
        if self.running:
            self.stop()
            return
        try:
            self.audio.start(self.tempo.value(), self.beats.value(), self.accent.isChecked(), self.volume.value() / 100)
        except Exception as exc:
            self.audio.stop()
            self.beat_label.setText('Audio unavailable')
            self.beat_label.setToolTip(str(exc))
            return
        self.running = True
        self.toggle.setText('Stop')
        self.beat_label.setToolTip('')
        self.timer.start()
        self.update_beat()

    def update_beat(self):
        if self.audio.failed():
            self.stop()
            self.beat_label.setText('Audio unavailable')
            return
        beat = self.audio.current_beat()
        self.beat_label.setText(f'Beat {beat + 1} / {self.beats.value()}' if beat >= 0 else 'Starting…')

    def stop(self):
        self.timer.stop()
        self.audio.stop()
        self.running = False
        self.toggle.setText('Start')
        self.beat_label.setText('Stopped')
