"""Common major/minor progressions with standard-tuning guitar voicings."""
from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton, QFrame

from guitar_practice.theory import STANDARD, PRESETS, note_name
from guitar_practice.theme import ACCENT


PROGRESSIONS = {
    'Major': (
        ('I', 'V', 'vi', 'IV'), ('I', 'vi', 'IV', 'V'), ('ii', 'V', 'I'),
        ('I', 'IV', 'V'), ('vi', 'IV', 'I', 'V'), ('I', 'V', 'IV', 'I'),
    ),
    'Minor': (
        ('i', 'VI', 'III', 'VII'), ('i', 'iv', 'v'), ('i', 'iv', 'V'),
        ('i', 'VII', 'VI', 'VII'), ('i', 'VI', 'iv', 'V'), ('i', 'VI', 'VII', 'i'),
    ),
}
DEGREES = {'I': (0, False), 'ii': (1, True), 'iii': (2, True), 'IV': (3, False),
           'V': (4, False), 'vi': (5, True), 'i': (0, True), 'III': (2, False),
           'iv': (3, True), 'v': (4, True), 'VI': (5, False), 'VII': (6, False)}
OPEN_SHAPES = {
    (0, False): PRESETS['C major'], (2, False): PRESETS['D major'],
    (7, False): PRESETS['G major'], (9, True): PRESETS['A minor'],
    (4, True): (0, 2, 2, 0, 0, 0), (4, False): (0, 2, 2, 1, 0, 0),
    (9, False): (-1, 0, 2, 2, 2, 0), (2, True): (-1, -1, 0, 2, 3, 1),
}


def chord_shape(root, minor):
    if (root, minor) in OPEN_SHAPES:
        return OPEN_SHAPES[root, minor]
    low_e, a_string = (root - 4) % 12, (root - 9) % 12
    if low_e <= a_string:
        f = low_e
        return (f, f + 2, f + 2, f if minor else f + 1, f, f)
    f = a_string
    return (-1, f, f + 2, f + 2, f + 1 if minor else f + 2, f)


@dataclass(frozen=True)
class ProgressionChord:
    degree: str
    root: int
    minor: bool
    frets: tuple

    @property
    def name(self):
        return note_name(self.root) + ('m' if self.minor else '')

    @property
    def intervals(self):
        return (0, 3, 7) if self.minor else (0, 4, 7)


def progression_chords(root, mode, degrees):
    offsets = (0, 2, 4, 5, 7, 9, 11) if mode == 'Major' else (0, 2, 3, 5, 7, 8, 10)
    chords = []
    for degree in degrees:
        number, minor = DEGREES[degree]
        pitch = (root + offsets[number]) % 12
        chords.append(ProgressionChord(degree, pitch, minor, chord_shape(pitch, minor)))
    return tuple(chords)


class ProgressionsPage(QWidget):
    load_requested = Signal(object)
    hear_requested = Signal(object)

    def __init__(self, board_factory):
        super().__init__()
        self.selected_index = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(18)
        controls = QHBoxLayout()
        self.root_select = QComboBox()
        self.root_select.addItems(note_name(root) for root in range(12))
        self.mode_select = QComboBox()
        self.mode_select.addItems(PROGRESSIONS)
        self.progression_select = QComboBox()
        for title, widget, stretch in (('KEY', self.root_select, 1), ('MODE', self.mode_select, 1), ('PROGRESSION', self.progression_select, 3)):
            field = QVBoxLayout()
            field.addWidget(QLabel(title))
            field.addWidget(widget)
            controls.addLayout(field, stretch)
        layout.addLayout(controls)
        self.sequence_label = QLabel()
        self.sequence_label.setObjectName('scaleTitle')
        self.sequence_label.setWordWrap(True)
        layout.addWidget(self.sequence_label)
        self.chord_row = QHBoxLayout()
        layout.addLayout(self.chord_row)
        self.mode_note = QLabel('Major V uses the raised seventh of the minor key.')
        self.mode_note.setWordWrap(True)
        layout.addWidget(self.mode_note)
        panel = QFrame()
        panel.setObjectName('panel')
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 12)
        panel_layout.addWidget(QLabel('CHORD SHAPE   /   STANDARD TUNING'))
        self.chord_title = QLabel()
        self.chord_title.setObjectName('scaleTitle')
        panel_layout.addWidget(self.chord_title)
        self.board = board_factory()
        self.board.setEnabled(False)
        self.board.setFixedHeight(310)
        self.board.setAccessibleName('Selected progression chord in standard tuning')
        panel_layout.addWidget(self.board)
        self.notes_label = QLabel()
        panel_layout.addWidget(self.notes_label)
        actions = QHBoxLayout()
        self.hear_button = QPushButton('Hear chord')
        self.hear_button.setObjectName('primary')
        self.hear_button.clicked.connect(lambda: self.hear_requested.emit(self.chords[self.selected_index].frets))
        self.load_button = QPushButton('Open in Chord lab')
        self.load_button.clicked.connect(lambda: self.load_requested.emit(self.chords[self.selected_index].frets))
        actions.addWidget(self.hear_button)
        actions.addWidget(self.load_button)
        actions.addStretch()
        panel_layout.addLayout(actions)
        layout.addWidget(panel)
        layout.addStretch()
        self.root_select.currentIndexChanged.connect(self.refresh)
        self.mode_select.currentTextChanged.connect(self.populate)
        self.progression_select.currentIndexChanged.connect(self.refresh)
        self.populate()

    def populate(self, *_):
        self.progression_select.blockSignals(True)
        self.progression_select.clear()
        self.progression_select.addItems(' – '.join(degrees) for degrees in PROGRESSIONS[self.mode_select.currentText()])
        self.progression_select.blockSignals(False)
        self.selected_index = 0
        self.refresh()

    def refresh(self, *_):
        mode = self.mode_select.currentText()
        degrees = PROGRESSIONS[mode][self.progression_select.currentIndex()]
        self.chords = progression_chords(self.root_select.currentIndex(), mode, degrees)
        self.sequence_label.setText('  →  '.join(chord.name for chord in self.chords))
        self.mode_note.setVisible(mode == 'Minor' and 'V' in degrees)
        while self.chord_row.count():
            item = self.chord_row.takeAt(0)
            item.widget().deleteLater()
        self.chord_buttons = []
        for index, chord in enumerate(self.chords):
            button = QPushButton(f'{index + 1}.  {chord.degree} · {chord.name}')
            button.setCheckable(True)
            button.clicked.connect(lambda _checked=False, index=index: self.select_chord(index))
            self.chord_row.addWidget(button, 1)
            self.chord_buttons.append(button)
        self.select_chord(min(self.selected_index, len(self.chords) - 1))

    def select_chord(self, index):
        self.selected_index = index
        chord = self.chords[index]
        for number, button in enumerate(self.chord_buttons):
            button.setChecked(number == index)
            button.setStyleSheet(f'font-weight: 600; color: {ACCENT};' if number == index else '')
        self.chord_title.setText(f'{chord.name}  ·  {chord.degree}')
        self.notes_label.setText('NOTES   ' + '   ·   '.join(note_name(chord.root + n) for n in chord.intervals))
        self.board.frets = list(chord.frets)
        self.board.tuning = STANDARD
        self.board.root = chord.root
        self.board.intervals = chord.intervals
        self.board.update()

    def set_playing(self, playing):
        self.hear_button.setEnabled(not playing)
        self.hear_button.setText('Playing…' if playing else 'Hear chord')
