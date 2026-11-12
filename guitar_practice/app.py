import io
import json
import math
import os
import random
import struct
import sys
import threading
import wave
from pathlib import Path

from guitar_practice.metronome import MetronomeBar
from guitar_practice.interval_explorer import IntervalExplorer
from guitar_practice.exercises import ExercisesPage
from guitar_practice.songs import SongsPage
from guitar_practice.theme import BG, PANEL, TEXT, MUTED, ACCENT, BORDER, FRET, STRING, DOT

from PySide6.QtCore import Qt, QRectF, Signal, QTimer, QUrl
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QIcon
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QComboBox, QFrame, QListWidget,
    QInputDialog, QMessageBox, QAbstractItemView, QSizePolicy, QTabWidget, QScrollArea)

from guitar_practice.theory import (STANDARD, TUNINGS, PRESETS, analyze,
    sounding_notes, note_name, interval_name, SCALES, scale_positions)

class Fretboard(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.frets = list(PRESETS['C major'])
        self.tuning = STANDARD
        self.root = 0
        self.intervals = (0, 4, 7)
        self.flats = False
        self.setMinimumSize(760, 310)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip('Click a fret to select it; click it again to mute. The left marker shows open notes or × for muted strings. Click the open position to open a string; click an open note to mute it.')
        self.active_string = 0

    def geometry_values(self):
        return 94, 55, (self.width() - 200) / 15, (self.height() - 102) / 5

    def string_label(self, string):
        fret = self.frets[string]
        return '×' if fret < 0 else note_name(self.tuning[string], self.flats) if fret == 0 else ''

    def string_interval(self, string):
        fret = self.frets[string]
        if fret < 0 or self.root is None:
            return ''
        label = interval_name(self.tuning[string] + fret - self.root, self.intervals)
        return 'O' if label == '1' else label

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        x0, y0, fw, sh = self.geometry_values()
        p.setFont(QFont('Segoe UI', 10))
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(self.width() - 91, 8, 88, 24), Qt.AlignmentFlag.AlignCenter, 'INTERVAL')
        for fret in range(1, 16):
            x = x0 + (fret - .5) * fw
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(x - 20, 8, 40, 24), Qt.AlignmentFlag.AlignCenter, str(fret))
            if fret in (3, 5, 7, 9, 12, 15):
                p.setBrush(QColor('#d4dde2'))
                p.setPen(Qt.PenStyle.NoPen)
                for dy in (-9, 9) if fret == 12 else (0,):
                    p.drawEllipse(QRectF(x - 3, y0 + sh * 2.5 + dy - 3, 6, 6))
        for fret in range(16):
            p.setPen(QPen(QColor('#657781' if fret == 0 else FRET), 5 if fret == 0 else 1.5))
            p.drawLine(int(x0 + fret * fw), int(y0 - 16), int(x0 + fret * fw), int(y0 + 5 * sh + 16))
        for row in range(6):
            string = 5 - row
            y = y0 + row * sh
            p.setPen(QPen(QColor(STRING), 1 + string * .35))
            p.drawLine(int(x0), int(y), int(x0 + 15 * fw), int(y))
            p.setFont(QFont('Segoe UI', 10))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(0, y - 14, 30, 28), Qt.AlignmentFlag.AlignCenter, str(6 - string))
            fret = self.frets[string]
            if fret <= 0:
                is_root = fret == 0 and self.tuning[string] % 12 == self.root
                p.setPen(QPen(QColor(ACCENT if fret == 0 else BORDER), 1.5))
                p.setBrush(QColor(ACCENT if is_root else DOT if fret == 0 else PANEL))
                p.drawEllipse(QRectF(47, y - 17, 34, 34))
                p.setPen(QColor('#ffffff' if is_root else TEXT))
                p.setFont(QFont('Segoe UI', 10, QFont.Weight.Bold))
                p.drawText(QRectF(44, y - 15, 40, 30), Qt.AlignmentFlag.AlignCenter, self.string_label(string))
            if fret > 0:
                cx = x0 + (fret - .5) * fw
                pitch = self.tuning[string] + fret
                is_root = pitch % 12 == self.root
                p.setPen(QPen(QColor(ACCENT), 2))
                p.setBrush(QColor(ACCENT if is_root else DOT))
                radius = min(18, fw * .46)
                p.drawEllipse(QRectF(cx - radius, y - radius, radius * 2, radius * 2))
                p.setPen(QColor('#ffffff' if is_root else TEXT))
                p.setFont(QFont('Segoe UI', 9, QFont.Weight.Bold))
                label = note_name(pitch, self.flats)
                p.drawText(QRectF(cx - 20, y - 15, 40, 30), Qt.AlignmentFlag.AlignCenter, label)
            p.setFont(QFont('Segoe UI', 11, QFont.Weight.Bold))
            p.setPen(QColor(ACCENT))
            p.drawText(QRectF(self.width() - 91, y - 15, 88, 30), Qt.AlignmentFlag.AlignCenter, self.string_interval(string))
        p.end()

    def mousePressEvent(self, event):
        x0, y0, fw, sh = self.geometry_values()
        x, y = event.position().x(), event.position().y()
        row = round((y - y0) / sh)
        if not 0 <= row <= 5 or abs(y - (y0 + row * sh)) > sh * .48:
            return
        string = 5 - row
        self.active_string = string
        if 43 <= x < x0:
            fret = -1 if self.frets[string] == 0 else 0
        elif x0 <= x < x0 + fw * 15:
            fret = int((x - x0) / fw) + 1
        else:
            return
        self.frets[string] = -1 if self.frets[string] == fret else fret
        self.changed.emit()

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            delta = 1 if key == Qt.Key.Key_Right else -1
            self.frets[self.active_string] = max(-1, min(15, self.frets[self.active_string] + delta))
        elif key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self.active_string = max(0, min(5, self.active_string + (1 if key == Qt.Key.Key_Up else -1)))
        elif key == Qt.Key.Key_X:
            self.frets[self.active_string] = -1
        else:
            return super().keyPressEvent(event)
        self.changed.emit()


def make_audio(notes):
    """Synthesize a short, gently strummed plucked-string chord as PCM WAV."""
    rate, seconds, delay = 22050, 2.6, .045
    samples = [0.0] * int(rate * (seconds + delay * len(notes)))
    rng = random.Random(12)
    for i, midi in enumerate(notes):
        frequency = 440 * 2 ** ((midi - 69) / 12)
        period = max(2, round(rate / frequency))
        ring = [rng.uniform(-1, 1) for _ in range(period)]
        start = int(i * delay * rate)
        for t in range(int(seconds * rate)):
            pos = t % period
            value = ring[pos]
            ring[pos] = .497 * (value + ring[(pos + 1) % period])
            samples[start + t] += value * min(1, t / 100) * math.exp(-t / rate * .55)
    peak = max(.01, max(abs(x) for x in samples))
    pcm = b''.join(struct.pack('<h', int(x / peak * 24000)) for x in samples)
    output = io.BytesIO()
    with wave.open(output, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(pcm)
    return output.getvalue()


class ScaleFretboard(QWidget):
    def __init__(self):
        super().__init__()
        self.root = 0
        self.scale = next(iter(SCALES))
        self.tuning = STANDARD
        self.flats = False
        self.labels = 'Notes'
        self.setMinimumSize(760, 330)
        self.setMouseTracking(True)
        self.setAccessibleName('Scale fretboard, open strings through fret 15')

    def geometry_values(self):
        return 94, 56, (self.width() - 118) / 15, (self.height() - 102) / 5

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        x0, y0, fw, sh = self.geometry_values()
        p.setFont(QFont('Segoe UI', 10))
        for fret in range(16):
            cx = 65 if fret == 0 else x0 + (fret - .5) * fw
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(cx - 20, 8, 40, 24), Qt.AlignmentFlag.AlignCenter, 'O' if fret == 0 else str(fret))
            p.setPen(QPen(QColor('#657781' if fret == 0 else FRET), 4 if fret == 0 else 1))
            p.drawLine(int(x0 + fret * fw), int(y0 - 20), int(x0 + fret * fw), int(y0 + 5 * sh + 20))
            if fret in (3, 5, 7, 9, 12, 15):
                cx = x0 + (fret - .5) * fw
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor('#d4dde2'))
                for offset in (-8, 8) if fret == 12 else (0,):
                    p.drawEllipse(QRectF(cx - 3, y0 + 2.5 * sh + offset - 3, 6, 6))
        for string in range(6):
            y = y0 + (5 - string) * sh
            p.setPen(QPen(QColor(STRING), 1 + (5 - string) * .2))
            p.drawLine(int(x0), int(y), int(x0 + 15 * fw), int(y))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(0, y - 14, 36, 28), Qt.AlignmentFlag.AlignCenter, note_name(self.tuning[string], self.flats))
        radius = min(17, fw * .43, sh * .43)
        for string, fret, pitch, degree in scale_positions(self.root, self.scale, self.tuning):
            cx = 65 if fret == 0 else x0 + (fret - .5) * fw
            y = y0 + (5 - string) * sh
            is_root = pitch % 12 == self.root
            p.setPen(QPen(QColor(ACCENT if is_root else '#a9c9b9'), 1))
            p.setBrush(QColor(ACCENT if is_root else DOT))
            p.drawEllipse(QRectF(cx - radius, y - radius, 2 * radius, 2 * radius))
            p.setFont(QFont('Segoe UI', 9, QFont.Weight.Bold))
            p.setPen(QColor('#ffffff' if is_root else TEXT))
            text = degree if self.labels == 'Intervals' else note_name(pitch, self.flats)
            p.drawText(QRectF(cx - 20, y - 15, 40, 30), Qt.AlignmentFlag.AlignCenter, text)
        p.end()

    def mouseMoveEvent(self, event):
        x0, y0, fw, sh = self.geometry_values()
        row = round((event.position().y() - y0) / sh)
        x = event.position().x()
        fret = 0 if 45 <= x < x0 else int((x - x0) / fw) + 1 if x >= x0 else -1
        for string, f, pitch, degree in scale_positions(self.root, self.scale, self.tuning):
            if 5 - string == row and f == fret and abs(event.position().y() - (y0 + row * sh)) < 20:
                self.setToolTip(f'{note_name(pitch, self.flats, True)} · degree {degree} · string {6 - string} · ' + ('open' if f == 0 else f'fret {f}'))
                return
        self.setToolTip('')


class ScaleExplorer(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(18)
        selectors = QHBoxLayout()
        self.root_select = QComboBox()
        self.root_select.addItems([note_name(pc) for pc in range(12)])
        self.scale_select = QComboBox()
        self.scale_select.addItems(SCALES)
        self.tuning_select = QComboBox()
        self.tuning_select.addItems(TUNINGS)
        self.label_select = QComboBox()
        self.label_select.addItems(['Notes', 'Intervals'])
        for label, widget, stretch in [('ROOT', self.root_select, 1), ('SCALE', self.scale_select, 3), ('TUNING', self.tuning_select, 3)]:
            field = QVBoxLayout()
            field.addWidget(QLabel(label))
            field.addWidget(widget)
            selectors.addLayout(field, stretch)
        layout.addLayout(selectors)
        panel = QFrame()
        panel.setObjectName('panel')
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 12)
        toolbar = QHBoxLayout()
        toolbar.addWidget(QLabel('SCALE MAP   /   OPEN STRINGS – FRET 15'))
        toolbar.addStretch()
        toolbar.addWidget(self.label_select)
        panel_layout.addLayout(toolbar)
        self.board = ScaleFretboard()
        panel_layout.addWidget(self.board)
        panel_layout.addWidget(QLabel('Filled green = root   ·   Pale green = scale tone   ·   O = open string   ·   Hover a note for its position'))
        layout.addWidget(panel)
        details = QFrame()
        details.setObjectName('panel')
        detail_layout = QVBoxLayout(details)
        detail_layout.setContentsMargins(22, 18, 22, 18)
        self.scale_title = QLabel()
        self.scale_title.setObjectName('scaleTitle')
        self.scale_notes = QLabel()
        self.scale_notes.setTextFormat(Qt.TextFormat.RichText)
        self.formula = QLabel()
        detail_layout.addWidget(self.scale_title)
        detail_layout.addWidget(self.scale_notes)
        detail_layout.addWidget(self.formula)
        layout.addWidget(details)
        layout.addStretch()
        self.root_select.currentIndexChanged.connect(self.refresh)
        self.scale_select.currentIndexChanged.connect(self.refresh)
        self.tuning_select.currentIndexChanged.connect(self.refresh)
        self.label_select.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def refresh(self, *_):
        self.board.root = self.root_select.currentIndex()
        self.board.scale = self.scale_select.currentText()
        self.board.tuning = TUNINGS[self.tuning_select.currentText()]
        self.board.flats = False
        self.board.labels = self.label_select.currentText()
        intervals, degrees = SCALES[self.board.scale]
        self.scale_title.setText(note_name(self.board.root, self.board.flats) + ' ' + self.board.scale)
        self.scale_notes.setText(' &nbsp; · &nbsp; '.join(f'<b style="color:{ACCENT}">{note_name(self.board.root + n, self.board.flats)}</b>' for n in intervals))
        self.formula.setText('DEGREES   ' + '   ·   '.join(degrees))
        self.board.update()


class MainWindow(QMainWindow):
    playback_done = Signal(str)

    def __init__(self, storage_path=None):
        super().__init__()
        self.setWindowTitle('Fretwork · Guitar practice')
        self.resize(1160, 940)
        self.setMinimumSize(1000, 740)
        self.storage_path = Path(storage_path) if storage_path else Path(os.getenv('LOCALAPPDATA', str(Path.home()))) / 'Fretwork' / 'shapes.json'
        self.saved = []
        self.matches = []
        self.playing = False
        self.load_saved()
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(32, 24, 32, 20)
        layout.setSpacing(16)
        header = QHBoxLayout()
        title = QLabel(f'fretwork <span style="color:{ACCENT}">/</span>')
        title.setObjectName('brand')
        header.addWidget(title)
        header.addStretch()
        header.addWidget(QLabel('GUITAR PRACTICE  /  CHORD LAB'))
        layout.addLayout(header)
        controls = QHBoxLayout()
        self.tuning = QComboBox()
        self.tuning.addItems(TUNINGS)
        self.tuning.currentTextChanged.connect(self.change_tuning)
        controls.addWidget(self.tuning, 2)
        controls.addStretch()
        controls.addWidget(self.button('− Semitone', lambda: self.transpose(-1)))
        controls.addWidget(self.button('+ Semitone', lambda: self.transpose(1)))
        layout.addLayout(controls)
        board_panel = QFrame()
        board_panel.setObjectName('panel')
        board_panel.setFixedHeight(415)
        board_layout = QVBoxLayout(board_panel)
        board_layout.setContentsMargins(18, 12, 18, 12)
        caption = QHBoxLayout()
        caption.addWidget(QLabel('01  /  BUILD A SHAPE'))
        caption.addStretch()
        caption.addWidget(QLabel('Side note = open string    × = muted    ● = root'))
        board_layout.addLayout(caption)
        self.board = Fretboard()
        self.board.changed.connect(self.refresh)
        board_layout.addWidget(self.board, 1)
        footer = QHBoxLayout()
        self.shape_label = QLabel()
        footer.addWidget(self.shape_label)
        footer.addStretch()
        footer.addWidget(self.button('Clear', self.clear))
        self.play_button = self.button('Hear chord', self.play)
        self.play_button.setObjectName('primary')
        footer.addWidget(self.play_button)
        footer.addWidget(self.button('Save shape', self.save_shape))
        board_layout.addLayout(footer)
        layout.addWidget(board_panel)
        lower = QHBoxLayout()
        result_panel = QFrame()
        result_panel.setObjectName('panel')
        results = QVBoxLayout(result_panel)
        results.setContentsMargins(20, 16, 20, 16)
        results.addWidget(QLabel('02  /  CHORD IDENTITY'))
        self.chord_title = QLabel()
        self.chord_title.setObjectName('chord')
        self.chord_title.setWordWrap(True)
        self.chord_title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        results.addWidget(self.chord_title)
        self.description = QLabel()
        self.description.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        results.addWidget(self.description)
        self.tones = QLabel()
        self.tones.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.tones.setTextFormat(Qt.TextFormat.RichText)
        results.addWidget(self.tones)
        results.addWidget(QLabel('Other readings · select to explore'))
        self.alternatives = QComboBox()
        self.alternatives.currentIndexChanged.connect(self.select_match)
        results.addWidget(self.alternatives)
        lower.addWidget(result_panel, 3)
        library_panel = QFrame()
        library_panel.setObjectName('panel')
        library = QVBoxLayout(library_panel)
        library.setContentsMargins(20, 16, 20, 16)
        library.addWidget(QLabel('03  /  SHAPE LIBRARY'))
        self.presets = QComboBox()
        self.presets.addItem('Try a standard-tuning shape…')
        self.presets.addItems(PRESETS)
        self.presets.activated.connect(self.load_preset)
        library.addWidget(self.presets)
        self.saved_list = QListWidget()
        self.saved_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.saved_list.itemDoubleClicked.connect(lambda _: self.recall_shape())
        library.addWidget(self.saved_list, 1)
        actions = QHBoxLayout()
        actions.addWidget(self.button('Load saved', self.recall_shape))
        actions.addWidget(self.button('Remove', self.remove_shape))
        library.addLayout(actions)
        lower.addWidget(library_panel, 2)
        layout.addLayout(lower, 1)
        self.status = QLabel()
        self.status.hide()
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.status)
        self.playback_done.connect(self.finish_playback)
        self.update_library()
        self.refresh()
        self.chord_page = self.takeCentralWidget()
        self.scales = ScaleExplorer()
        self.intervals = IntervalExplorer()
        self.exercises = ExercisesPage(self.storage_path.with_name('exercise_progress.json'))
        self.songs = SongsPage(self.storage_path.with_name('songs.json'))
        self.tabs = QTabWidget()
        for page, name in [(self.chord_page, 'Chord lab'), (self.scales, 'Scale explorer'), (self.intervals, 'Intervals'), (self.exercises, 'Exercises')]:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setWidget(page)
            self.tabs.addTab(scroll, name)
        self.tabs.addTab(self.songs, 'Songs')
        self.tabs.currentChanged.connect(lambda index: self.songs.activate() if index == 4 else None)
        shell = QWidget()
        shell_layout = QVBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        shell_layout.addWidget(self.tabs, 1)
        self.metronome = MetronomeBar()
        self.exercises.tempo_requested.connect(self.set_exercise_tempo)
        self.exercises.capture_requested.connect(lambda: self.exercises.save_achieved_tempo(self.metronome.tempo.value()))
        shell_layout.addWidget(self.metronome)
        self.setCentralWidget(shell)

    def closeEvent(self, event):
        self.metronome.stop()
        self.songs.shutdown()
        super().closeEvent(event)

    def set_exercise_tempo(self, bpm, beats):
        self.metronome.tempo.setValue(bpm)
        if beats > 0:
            self.metronome.beats.setValue(beats)

    def button(self, text, callback):
        button = QPushButton(text)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(callback)
        return button

    def show_status(self, text):
        self.status.setText(text)
        self.status.show()

    def refresh(self, *_):
        self.board.flats = False
        notes = sounding_notes(self.board.frets, self.board.tuning)
        self.matches = analyze(notes)
        self.shape_label.setText('LOW → HIGH   ' + '  '.join('×' if f < 0 else str(f) for f in self.board.frets))
        self.alternatives.blockSignals(True)
        self.alternatives.clear()
        self.alternatives.addItems([c.name(self.board.flats) for c in self.matches])
        self.alternatives.setEnabled(bool(self.matches))
        self.alternatives.blockSignals(False)
        self.play_button.setEnabled(bool(notes) and not self.playing)
        self.select_match(0)

    def select_match(self, index):
        notes = sounding_notes(self.board.frets, self.board.tuning)
        flats = self.board.flats
        if self.matches and index >= 0:
            chord = self.matches[index]
            self.board.root, self.board.intervals = chord.root, tuple(sorted(chord.sounding_intervals))
            self.chord_title.setText(chord.name(flats))
            self.chord_title.setStyleSheet(f'font-size: {max(16, min(38, 700 // max(1, len(chord.name(flats)))))}px;')
            self.description.setText(chord.description + (' · inversion, bass ' + note_name(chord.bass, flats) if chord.root != chord.bass else ' · root position') + (' · fifth omitted' if chord.omitted_fifth else ''))
            pitches = sorted(set(n % 12 for n in notes), key=lambda p: (p - chord.root) % 12)
            self.tones.setText(' &nbsp; · &nbsp; '.join(f'<b style="color:{ACCENT}">{note_name(p, flats)}</b>  {interval_name(p - chord.root, self.board.intervals)}' for p in pitches))
            self.chord_title.setToolTip(chord.name(flats))
            self.description.setToolTip(self.description.text())
        else:
            self.board.root, self.board.intervals = None, ()
            self.chord_title.setText('Choose a shape')
            self.chord_title.setStyleSheet('font-size: 38px;')
            self.chord_title.setToolTip('')
            self.description.setText('Select frets or open strings to identify a chord.')
            self.tones.setText(' · '.join(note_name(n, flats, True) for n in sorted(set(notes))))
        self.board.update()

    def clear(self):
        self.board.frets = [-1] * 6
        self.refresh()

    def change_tuning(self, name):
        self.board.tuning = TUNINGS[name]
        self.refresh()

    def transpose(self, delta):
        active = [f for f in self.board.frets if f >= 0]
        if not active or any(not 0 <= f + delta <= 15 for f in active):
            self.show_status('Cannot move this shape beyond the open string or fret 15.')
            return
        self.board.frets = [f + delta if f >= 0 else -1 for f in self.board.frets]
        self.refresh()

    def load_preset(self, index):
        if index < 1:
            return
        self.tuning.setCurrentIndex(0)
        self.board.frets = list(PRESETS[self.presets.itemText(index)])
        self.presets.setCurrentIndex(0)
        self.refresh()
        self.show_status('Loaded a library shape in standard tuning.')

    def play(self):
        notes = sounding_notes(self.board.frets, self.board.tuning)
        if not notes or self.playing:
            return
        self.playing = True
        self.play_button.setEnabled(False)
        self.play_button.setText('Playing…')
        def worker():
            error = ''
            try:
                import winsound
                winsound.PlaySound(make_audio(notes), winsound.SND_MEMORY)
            except Exception as exc:
                error = str(exc)
            self.playback_done.emit(error)
        threading.Thread(target=worker, daemon=True).start()

    def finish_playback(self, error):
        self.playing = False
        self.play_button.setText('Hear chord')
        self.refresh()
        if error:
            self.show_status('Audio unavailable: ' + error)

    def load_saved(self):
        try:
            data = json.loads(self.storage_path.read_text(encoding='utf-8'))
            if not isinstance(data, list):
                return
            for shape in data:
                if isinstance(shape, dict) and shape.get('tuning') == 'Half step down · E♭ A♭ D♭ G♭ B♭ E♭':
                    shape['tuning'] = 'Half step down · D♯ G♯ C♯ F♯ A♯ D♯'
            self.saved = [s for s in data if isinstance(s, dict) and isinstance(s.get('name'), str)
                and s.get('tuning') in TUNINGS and isinstance(s.get('frets'), list)
                and len(s['frets']) == 6 and all(type(f) is int and -1 <= f <= 15 for f in s['frets'])]
        except (OSError, ValueError, TypeError):
            pass

    def persist(self, shapes):
        try:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.storage_path.with_suffix('.tmp')
            temporary.write_text(json.dumps(shapes, ensure_ascii=False, indent=2), encoding='utf-8')
            temporary.replace(self.storage_path)
            self.saved = shapes
            self.update_library()
            return True
        except OSError as exc:
            QMessageBox.warning(self, 'Could not save shapes', str(exc))
            return False

    def save_shape(self):
        if not sounding_notes(self.board.frets, self.board.tuning):
            self.show_status('Add a note before saving a shape.')
            return
        name, ok = QInputDialog.getText(self, 'Save shape', 'Name this shape:', text=self.chord_title.text())
        if ok and name.strip():
            if self.persist(self.saved + [{'name': name.strip(), 'frets': self.board.frets[:], 'tuning': self.tuning.currentText()}]):
                self.show_status('Shape saved on this computer.')

    def update_library(self):
        self.saved_list.clear()
        self.saved_list.addItems([s['name'] + '   /   ' + ' '.join('×' if f < 0 else str(f) for f in s['frets']) for s in self.saved])
        if not self.saved:
            self.saved_list.addItem('Your saved shapes will appear here.')
            self.saved_list.item(0).setFlags(Qt.ItemFlag.NoItemFlags)

    def recall_shape(self):
        index = self.saved_list.currentRow()
        if not 0 <= index < len(self.saved):
            return
        shape = self.saved[index]
        self.tuning.setCurrentText(shape['tuning'])
        self.board.frets = shape['frets'][:]
        self.refresh()
        self.show_status('Loaded ' + shape['name'])

    def remove_shape(self):
        index = self.saved_list.currentRow()
        if 0 <= index < len(self.saved):
            self.persist(self.saved[:index] + self.saved[index + 1:])


STYLE = f'''
QWidget {{ background: {BG}; color: {TEXT}; font: 10pt "Segoe UI"; }}
QLabel {{ background: transparent; color: {MUTED}; }}
QLabel#brand {{ font-size: 24px; font-weight: 700; color: {TEXT}; }}
QLabel#headline {{ font-size: 30px; font-weight: 600; color: {TEXT}; }}
QLabel#chord {{ font-size: 38px; font-weight: 600; color: {ACCENT}; }}
QLabel#scaleTitle {{ font-size: 26px; font-weight: 600; color: {ACCENT}; }}
QFrame#panel {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 12px; }}
QFrame#panel QLabel {{ background: transparent; }}
QPushButton, QComboBox {{ padding: 9px 12px; border: 1px solid #cbd6dd; border-radius: 6px; background: #ffffff; color: {TEXT}; }}
QPushButton:hover {{ background: {DOT}; border-color: {ACCENT}; }}
QPushButton:focus, QComboBox:focus {{ border: 1px solid {ACCENT}; }}
QPushButton:disabled {{ color: #8b9ba5; background: #f0f3f5; }}
QPushButton#primary {{ background: {ACCENT}; color: #ffffff; font-weight: 700; }}
QPushButton#primary:disabled {{ background: #b5cabe; }}
QComboBox QAbstractItemView {{ background: {PANEL}; color: {TEXT}; selection-background-color: {DOT}; selection-color: {TEXT}; }}
QListWidget {{ background: #f8fafb; border: none; outline: none; font-size: 12px; }}
QListWidget::item {{ padding: 6px; border-radius: 4px; }}
QListWidget::item:selected {{ background: {DOT}; color: {TEXT}; }}
QInputDialog QLabel {{ color: {TEXT}; }}
QLineEdit {{ padding: 8px; border: 1px solid {BORDER}; background: {PANEL}; }}
QTabWidget::pane {{ border: none; border-top: 1px solid {BORDER}; }}
QTabBar::tab {{ background: {BG}; color: {MUTED}; padding: 14px 28px; border-bottom: 3px solid transparent; }}
QTabBar::tab:selected {{ background: {PANEL}; color: {ACCENT}; border-bottom: 3px solid {ACCENT}; font-weight: 600; }}
QTabBar::tab:hover {{ background: {DOT}; }}
QToolTip {{ background: {PANEL}; color: {TEXT}; border: 1px solid {BORDER}; padding: 6px; }}
QFrame#metronome {{ background: {PANEL}; border-top: 1px solid {BORDER}; }}
QFrame#metronome QLabel, QFrame#metronome QCheckBox {{ background: transparent; }}
QLabel#beatIndicator {{ color: {ACCENT}; font-weight: 600; }}
QSpinBox {{ background: {PANEL}; border: 1px solid #cbd6dd; border-radius: 6px; padding: 8px; }}
QSlider::groove:horizontal {{ background: {BORDER}; height: 5px; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {ACCENT}; width: 13px; margin: -5px 0; border-radius: 6px; }}
'''

def main():
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Fretwork.GuitarPractice')
    app = QApplication(sys.argv)
    app.setApplicationName('Fretwork')
    asset_root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent))
    app.setWindowIcon(QIcon(str(asset_root / 'assets' / 'fretwork.ico')))
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    if '--songs' in sys.argv:
        window.tabs.setCurrentIndex(4)
    if '--exercises' in sys.argv:
        window.tabs.setCurrentIndex(3)
        window.exercises.library.setCurrentText('Standard exercises')
    if '--smoke-test' in sys.argv:
        def smoke_test():
            try:
                assert window.chord_title.text() == 'C'
                assert not window.windowIcon().isNull()
                window.load_preset(4)
                assert window.chord_title.text() == 'Am'
                window.transpose(1)
                assert window.chord_title.text() == 'A♯m'
                assert len(make_audio([48, 52, 55])) > 1000
                window.clear()
                assert not window.play_button.isEnabled()
                window.tabs.setCurrentIndex(1)
                window.scales.root_select.setCurrentIndex(9)
                window.scales.scale_select.setCurrentText('Minor pentatonic')
                assert window.scales.scale_title.text() == 'A Minor pentatonic'
                assert len(scale_positions(9, 'Minor pentatonic')) == 42
                window.metronome.tempo.setValue(140)
                assert window.metronome.tempo.value() == 140
                assert window.metronome.isVisible()
                window.tabs.setCurrentIndex(2)
                window.intervals.board.reference = (1, 3)
                window.intervals.refresh()
                assert window.intervals.board.label_at(2, 5) == '5'
                window.tabs.setCurrentIndex(3)
                window.exercises.technique.setCurrentText('Tapping')
                window.exercises.tempo_button.click()
                assert window.metronome.tempo.value() == 60
                assert window.exercises.tab.images
                window.exercises.library.setCurrentText('10 Levels')
                window.exercises.level_select.setCurrentText('Level 10')
                assert window.exercises.tab.images
                assert window.exercises.tab.exercise.level_number == 10
                assert window.tabs.tabText(4) == 'Songs'
                window.exercises.library.setCurrentText('Standard exercises')
                assert len(window.exercises.tab.exercise.steps) == 48
                window.exercises.exercise_select.setCurrentIndex(1)
                assert len(window.exercises.tab.images) == 3
                window.exercises.tempo_button.click()
                assert window.metronome.beats.value() == 5
                app.exit(0)
            except Exception:
                app.exit(1)
        QTimer.singleShot(300, smoke_test)
    if '--audio-smoke-test' in sys.argv:
        def check_audio():
            sink = window.metronome.audio.sink
            ok = window.metronome.running and sink is not None and sink.processedUSecs() > 400000 and not window.metronome.audio.failed()
            window.metronome.stop()
            app.exit(0 if ok else 1)
        window.metronome.tempo.setValue(240)
        window.metronome.volume.setValue(20)
        window.metronome.toggle_playback()
        QTimer.singleShot(1200, check_audio)
    if '--song-viewer-smoke-test' in sys.argv:
        smoke_viewer = window.songs.viewer_factory(window.storage_path.parent / 'songsterr_browser', window)
        def check_viewer(ok):
            if not ok:
                app.exit(1)
                return
            smoke_viewer.page().runJavaScript('document.title = "Fretwork viewer check"; document.title', 0,
                lambda title: app.exit(0 if title == 'Fretwork viewer check' else 1))
        smoke_viewer.loadFinished.connect(check_viewer)
        smoke_viewer.setUrl(QUrl('about:blank'))
        QTimer.singleShot(25000, lambda: app.exit(1))
    sys.exit(app.exec())

if __name__ == '__main__':
    main()
