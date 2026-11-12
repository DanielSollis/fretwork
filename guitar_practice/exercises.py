"""Original practice drills using conventional guitar technique patterns."""
from dataclasses import dataclass
import json
import os
from pathlib import Path

from PySide6.QtCore import Qt, QRectF, Signal, QUrl
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QImage, QDesktopServices
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QFrame, QPushButton, QSpinBox

from guitar_practice.theme import TEXT, MUTED, ACCENT, FRET
from guitar_practice.imported_exercises import ASSET_ROOT, IMPORTED_EXERCISES, ImportedExercise


@dataclass(frozen=True)
class Step:
    string: int | None  # Conventional guitar numbering: 1 = high E, 6 = low E.
    fret: int | None
    action: str


@dataclass(frozen=True)
class Exercise:
    technique: str
    title: str
    level: str
    bpm: int
    subdivision: int
    steps: tuple
    instructions: tuple
    legend: str
    library_name: str = 'Original drills'

    @property
    def key(self):
        return EXERCISE_IDS[self.title]

    @property
    def library(self):
        return self.library_name


def picked(positions):
    return tuple(Step(string, fret, 'D' if i % 2 == 0 else 'U') for i, (string, fret) in enumerate(positions))


PICKING = 'D = downstroke · U = upstroke. Keep alternating across string changes.'
SWEEP = 'D = downstroke · U = upstroke · R = rest. Adjacent strokes in the same direction form one sweep.'
TAPPING = 'T = picking-hand tap · P = pull-off to the shown fret · H = fretting-hand hammer-on.'
HYBRID = 'p = pick downstroke · m = picking-hand middle finger · a = picking-hand ring finger.'

EXERCISES = (
    Exercise('Alternate picking', 'Single-string synchronization', 'Foundation', 60, 4,
        picked([(1, f) for f in [5, 7, 8, 7] * 4]),
        ('Use fretting fingers 1, 3, 4, 3 on frets 5, 7, 8, 7.',
         'Play four equal notes per click. Keep each pick stroke small and alternate D / U throughout.',
         'Loop the bar until every note is clear, then try the same pattern on the B string.'), PICKING),
    Exercise('Alternate picking', 'Chromatic string crossing', 'Foundation', 50, 4,
        picked([(2, f) for f in (5, 6, 7, 8)] + [(1, f) for f in (5, 6, 7, 8, 8, 7, 6, 5)] + [(2, f) for f in (8, 7, 6, 5)]),
        ('Assign fingers 1–4 to frets 5–8. Use one finger per fret.',
         'Continue D / U through the string changes and the repeated eighth-fret turnaround.',
         'Keep the fretting hand quiet and match the volume of the ascending and descending notes.'), PICKING),
    Exercise('Alternate picking', 'Three-note string changes', 'Developing', 55, 3,
        picked([(3, f) for f in (5, 7, 9)] + [(2, f) for f in (5, 6, 8, 8, 6, 5)] + [(3, f) for f in (9, 7, 5)]),
        ('Play triplets: three equally spaced notes per click.',
         'Use 1–2–4 on G-string frets 5–7–9 and 1–2–4 on B-string frets 5–6–8.',
         'Keep alternating when a string change starts with an upstroke. Repeat the top note at the turnaround.'), PICKING),
    Exercise('Sweep picking', 'Three-string minor arpeggio', 'Foundation', 45, 3,
        tuple(Step(s, f, a) for s, f, a in [(3, 9, 'D'), (2, 10, 'D'), (1, 8, 'D'), (1, 12, 'U'), (2, 10, 'U'), (3, 9, 'U')] * 2),
        ('This A minor shape uses G9, B10, and high-E8/12. Play three notes per click.',
         'Connect the first three downstrokes in one controlled sweep. Pick high-E12 upward, then continue upward across B and G.',
         'Release each fretted note as the next sounds. Aim for separated notes, rather than a ringing chord.'), SWEEP),
    Exercise('Sweep picking', 'Three-string major finger roll', 'Developing', 45, 3,
        tuple(Step(s, f, a) for s, f, a in [(3, 9, 'D'), (2, 8, 'D'), (1, 8, 'D'), (1, 12, 'U'), (2, 8, 'U'), (3, 9, 'U')] * 2),
        ('This C major arpeggio uses a finger roll between B8 and high-E8.',
         'Roll the index finger between the two eighth-fret notes, releasing one string as the other sounds.',
         'Use D / D / D then U / U / U. Keep three notes per click and listen for unwanted overlap.'), SWEEP),
    Exercise('Sweep picking', 'Five-string sweep and reset', 'Developing', 40, 2,
        tuple(Step(s, f, 'D') for s, f in [(5, 12), (4, 14), (3, 14), (2, 13), (1, 12)]) + (Step(None, None, 'R'),) * 3
        + tuple(Step(s, f, 'U') for s, f in [(1, 12), (2, 13), (3, 14), (4, 14), (5, 12)]) + (Step(None, None, 'R'),) * 3,
        ('Play the A minor arpeggio as eighth notes: two notes per click.',
         'Sweep downward in bar 1, then take the three written eighth-note rests to reset. Sweep upward in bar 2.',
         'Roll the fretting finger between D14 and G14 and mute unused strings. Keep each sweep evenly spaced.'), SWEEP),
    Exercise('Tapping', 'Single-string tap / pull / hammer', 'Foundation', 50, 3,
        tuple(Step(1, f, a) for f, a in [(12, 'T'), (5, 'P'), (8, 'H')] * 4),
        ('Fret high-E5 with the index finger. Tap high-E12 with a picking-hand finger.',
         'Pull off the tapping finger to sound fret 5, then hammer the fretting-hand pinky onto fret 8.',
         'Repeat T12 / P5 / H8 as triplets. Match the volume of all three notes and mute the other strings.'), TAPPING),
    Exercise('Tapping', 'Moving the tapped note', 'Developing', 45, 3,
        tuple(Step(1, f, a) for tap in (12, 13, 15, 13) for f, a in [(tap, 'T'), (5, 'P'), (8, 'H')]),
        ('Keep the fretting-hand notes at high-E5 and high-E8.',
         'Move only the tapped note: 12, 13, 15, then 13. Each group is T / P / H.',
         'Play one group per click. Land each tap close behind its fret and return to the same steady pull-off.'), TAPPING),
    Exercise('Tapping', 'Two-string tapping transfer', 'Developing', 45, 3,
        tuple(Step(s, f, a) for s, f, a in [(2, 10, 'T'), (2, 5, 'P'), (2, 8, 'H'), (1, 12, 'T'), (1, 5, 'P'), (1, 8, 'H')] * 2),
        ('On B, use T10 / P5 / H8. On high E, use T12 / P5 / H8.',
         'Move both hands to the new string together. Each three-note group occupies one click.',
         'Mute the string you leave before starting the next group, keeping both strings equally loud.'), TAPPING),
    Exercise('Hybrid picking', 'Bass and treble alternation', 'Foundation', 60, 2,
        tuple(Step(s, f, a) for s, f, a in [(5, 0, 'p'), (3, 2, 'm'), (5, 0, 'p'), (2, 1, 'a')] * 2),
        ('Hold the pick between thumb and index. Use middle finger on G2 and ring finger on B1.',
         'Alternate the picked open A with the higher notes. Play two notes per click.',
         'Pluck lightly and bring the finger-picked notes to the same volume as the picked bass notes.'), HYBRID),
    Exercise('Hybrid picking', 'Three-string rolling pattern', 'Developing', 50, 4,
        tuple(Step(s, 5, a) for s, a in [(3, 'p'), (2, 'm'), (1, 'a'), (2, 'm')] * 4),
        ('Fret G5, B5, and high-E5 as a small A minor shape.',
         'Repeat pick / middle / ring / middle as four equally spaced notes per click.',
         'Let the chord tones ring here. Keep the volume even and avoid pulling the strings away from the guitar.'), HYBRID),
    Exercise('Hybrid picking', 'Pentatonic string skips', 'Developing', 55, 2,
        tuple(Step(s, f, a) for s, f, a in [(3, 5, 'p'), (1, 5, 'm'), (3, 7, 'p'), (1, 8, 'm'), (3, 5, 'p'), (1, 8, 'm'), (3, 7, 'p'), (1, 5, 'm')]),
        ('Use the pick on G-string notes and the middle finger on high-E notes, skipping B.',
         'Play two notes per click. Prepare the picking-hand finger over high E before each pluck.',
         'Release or mute the previous note for a clean single-note line, keeping the skipped B string quiet.'), HYBRID),
)

# Explicit persistent identifiers keep saved progress independent of list order.
EXERCISE_IDS = {
    '1-2-3-4 alternate picking': 'standard_1234_alternate',
    'Single-string synchronization': 'alternate_single_string',
    'Chromatic string crossing': 'alternate_chromatic',
    'Three-note string changes': 'alternate_three_notes',
    'Three-string minor arpeggio': 'sweep_minor_three_strings',
    'Three-string major finger roll': 'sweep_major_roll',
    'Five-string sweep and reset': 'sweep_five_strings',
    'Single-string tap / pull / hammer': 'tapping_single_string',
    'Moving the tapped note': 'tapping_moving_note',
    'Two-string tapping transfer': 'tapping_two_strings',
    'Bass and treble alternation': 'hybrid_bass_treble',
    'Three-string rolling pattern': 'hybrid_roll',
    'Pentatonic string skips': 'hybrid_string_skips',
}

STANDARD_EXERCISES = (
    Exercise('Alternate picking', '1-2-3-4 alternate picking', 'Foundation', 60, 4,
        picked([(s, f) for s in range(6, 0, -1) for f in (1, 2, 3, 4)]
               + [(s, f) for s in range(1, 7) for f in (4, 3, 2, 1)]),
        (), PICKING + ' Fingers 1–4 play frets 1–4. Ascend from low E to high E, then descend 4–3–2–1 back to low E. Loop or move up one fret.',
        'Standard exercises'),
    ImportedExercise('ben_eller_punisher', 'Standard exercises', 'Alternate picking',
        'The Punisher — Ben Eller', 0, 75,
        tuple(f'notation/punisher-{page}.png' for page in range(1, 4)),
        'sources/ben_eller_punisher.pdf', 'The Punisher · Ben Eller', (1, 2, 3),
        author='Ben Eller', beats=5),
)
ALL_EXERCISES = IMPORTED_EXERCISES + STANDARD_EXERCISES
# Preserve existing saved records even though the former drills are no longer listed.
EXERCISE_KEYS = {exercise.key for exercise in EXERCISES + ALL_EXERCISES}


class ExerciseProgress:
    def __init__(self, path):
        self.path = Path(path)
        self.tempos = {}
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            values = data.get('tempos') if isinstance(data, dict) and data.get('version') == 1 else None
            if isinstance(values, dict):
                self.tempos = {key: bpm for key, bpm in values.items()
                               if key in EXERCISE_KEYS and type(bpm) is int and 30 <= bpm <= 300}
        except (OSError, ValueError):
            pass

    def save(self, key, bpm):
        if key not in EXERCISE_KEYS or type(bpm) is not int or not 30 <= bpm <= 300:
            raise ValueError('Choose a tempo between 30 and 300 BPM.')
        updated = {**self.tempos, key: bpm}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps({'version': 1, 'tempos': updated}, indent=2), encoding='utf-8')
        temporary.replace(self.path)
        self.tempos = updated


class ExerciseTablature(QWidget):
    def __init__(self):
        super().__init__()
        self.exercise = EXERCISES[0]
        self.images = []
        self.setMinimumSize(760, 335)
        self.setAccessibleName('Exercise guitar tablature, high E on top and low E on bottom')

    def set_exercise(self, exercise):
        self.exercise = exercise
        self.images = [QImage(str(ASSET_ROOT / name)) for name in exercise.images] if isinstance(exercise, ImportedExercise) else []
        if any(image.isNull() for image in self.images):
            raise RuntimeError('A practice notation image could not be loaded.')
        self.update_height()
        self.update()

    def update_height(self):
        height = sum(round(self.width() * image.height() / image.width()) for image in self.images) + 14 * max(0, len(self.images) - 1) if self.images else 335 * ((len(self.exercise.steps) + 15) // 16)
        if self.minimumHeight() != height or self.maximumHeight() != height:
            self.setFixedHeight(height)

    def resizeEvent(self, event):
        self.update_height()
        super().resizeEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.images:
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            y = 0
            for image in self.images:
                height = round(self.width() * image.height() / image.width())
                p.drawImage(QRectF(0, y, self.width(), height), image)
                y += height + 14
            p.end()
            return
        exercise = self.exercise
        for start in range(0, len(exercise.steps), 16):
            p.save()
            p.translate(0, (start // 16) * 335)
            self.paint_pattern(p, exercise, exercise.steps[start:start + 16], start)
            p.restore()
        p.end()

    def paint_pattern(self, p, exercise, steps, start):
        left, right, top, row = 68, self.width() - 24, 105, 30
        slot = (right - left) / len(steps)
        p.setFont(QFont('Segoe UI', 10))
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(0, 3, self.width(), 24), Qt.AlignmentFlag.AlignLeft,
                   f'STANDARD TUNING  /  4/4  /  {exercise.subdivision} NOTES PER CLICK  /  NOTES {start + 1}–{start + len(steps)}')
        p.drawText(QRectF(0, 37, 55, 24), Qt.AlignmentFlag.AlignLeft, 'Count')
        p.drawText(QRectF(0, 285, 55, 24), Qt.AlignmentFlag.AlignLeft, 'Hand')
        for i, string in enumerate(('e', 'B', 'G', 'D', 'A', 'E')):
            y = top + i * row
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(5, y - 13, 40, 26), Qt.AlignmentFlag.AlignCenter, string)
            p.setPen(QPen(QColor(FRET), 1.2))
            p.drawLine(left, y, right, y)
        for boundary in range(0, len(steps) + 1, 4 * exercise.subdivision):
            x = left + boundary * slot
            p.setPen(QPen(QColor(MUTED), 2))
            p.drawLine(int(x), top - 8, int(x), top + 5 * row + 8)
        for i, step in enumerate(steps):
            x = left + (i + .5) * slot
            sub = i % exercise.subdivision
            count = str((i // exercise.subdivision) % 4 + 1) if sub == 0 else {2: ('', '&'), 3: ('', 'trip', 'let'), 4: ('', 'e', '&', 'a')}[exercise.subdivision][sub]
            p.setFont(QFont('Segoe UI', 9))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(x - slot / 2, 37, slot, 24), Qt.AlignmentFlag.AlignCenter, count)
            y = top + ((step.string - 1) * row if step.string else 2.5 * row)
            rect = QRectF(x - 15, y - 13, 30, 26)
            p.fillRect(rect, QColor('#ffffff'))
            p.setFont(QFont('Consolas', 13, QFont.Weight.Bold))
            p.setPen(QColor(TEXT))
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(step.fret) if step.fret is not None else 'R')
            p.setFont(QFont('Segoe UI', 10, QFont.Weight.Bold))
            p.setPen(QColor(ACCENT))
            p.drawText(QRectF(x - slot / 2, 285, slot, 24), Qt.AlignmentFlag.AlignCenter, step.action)


class ExercisesPage(QWidget):
    tempo_requested = Signal(int, int)
    capture_requested = Signal()

    def __init__(self, progress_path=None):
        super().__init__()
        self.progress = ExerciseProgress(progress_path or Path(os.getenv('LOCALAPPDATA', str(Path.home()))) / 'Fretwork' / 'exercise_progress.json')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)
        filters = QHBoxLayout()
        self.library = QComboBox()
        self.library.addItems(['10 Levels', '1 Min Workout', 'Standard exercises'])
        self.level_select = QComboBox()
        for label, widget, stretch in [('LIBRARY', self.library, 2), ('LEVEL', self.level_select, 1)]:
            field = QVBoxLayout()
            field.addWidget(QLabel(label))
            field.addWidget(widget)
            filters.addLayout(field, stretch)
        layout.addLayout(filters)
        selectors = QHBoxLayout()
        self.technique = QComboBox()
        self.technique.addItems(dict.fromkeys(e.technique for e in EXERCISES))
        self.exercise_select = QComboBox()
        for title, widget, stretch in [('TECHNIQUE', self.technique, 1), ('EXERCISE', self.exercise_select, 2)]:
            field = QVBoxLayout()
            field.addWidget(QLabel(title))
            field.addWidget(widget)
            selectors.addLayout(field, stretch)
        layout.addLayout(selectors)
        self.title = QLabel()
        self.title.setStyleSheet(f'font-size: 24px; font-weight: 600; color: {ACCENT};')
        layout.addWidget(self.title)
        metadata = QHBoxLayout()
        self.metadata = QLabel()
        metadata.addWidget(self.metadata)
        metadata.addStretch()
        self.tempo_button = QPushButton()
        self.tempo_button.clicked.connect(self.set_tempo)
        metadata.addWidget(self.tempo_button)
        self.source_button = QPushButton('Open full PDF')
        self.source_button.clicked.connect(self.open_source)
        metadata.addWidget(self.source_button)
        layout.addLayout(metadata)
        progress_panel = QFrame()
        progress_panel.setObjectName('panel')
        progress_layout = QVBoxLayout(progress_panel)
        progress_layout.setContentsMargins(18, 12, 18, 12)
        progress_row = QHBoxLayout()
        progress_row.addWidget(QLabel('Achieved tempo'))
        self.achieved_tempo = QSpinBox()
        self.achieved_tempo.setRange(30, 300)
        self.achieved_tempo.setSuffix(' BPM')
        self.achieved_tempo.setAccessibleName('Achieved exercise tempo')
        progress_row.addWidget(self.achieved_tempo)
        self.save_tempo_button = QPushButton('Save tempo')
        self.save_tempo_button.clicked.connect(lambda: self.save_achieved_tempo())
        progress_row.addWidget(self.save_tempo_button)
        self.capture_tempo_button = QPushButton('Save current metronome')
        self.capture_tempo_button.clicked.connect(lambda: self.capture_requested.emit())
        progress_row.addWidget(self.capture_tempo_button)
        progress_row.addStretch()
        self.load_tempo_button = QPushButton('Use saved tempo')
        self.load_tempo_button.clicked.connect(self.load_saved_tempo)
        progress_row.addWidget(self.load_tempo_button)
        progress_layout.addLayout(progress_row)
        self.progress_status = QLabel()
        self.progress_status.setWordWrap(True)
        progress_layout.addWidget(self.progress_status)
        layout.addWidget(progress_panel)
        panel = QFrame()
        panel.setObjectName('panel')
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 14, 18, 14)
        self.tab = ExerciseTablature()
        panel_layout.addWidget(self.tab)
        self.legend = QLabel()
        self.legend.setWordWrap(True)
        panel_layout.addWidget(self.legend)
        layout.addWidget(panel)
        layout.addStretch()
        self.library.currentTextChanged.connect(self.populate_techniques)
        self.technique.currentTextChanged.connect(self.populate_levels)
        self.level_select.currentTextChanged.connect(self.populate)
        self.exercise_select.currentIndexChanged.connect(self.show_exercise)
        self.populate_techniques()

    def populate_techniques(self, *_):
        previous = self.technique.currentText()
        values = list(dict.fromkeys(e.technique for e in ALL_EXERCISES if e.library == self.library.currentText()))
        self.technique.blockSignals(True)
        self.technique.clear()
        self.technique.addItems(values)
        if previous in values:
            self.technique.setCurrentText(previous)
        self.technique.blockSignals(False)
        self.populate_levels()

    def populate_levels(self, *_):
        previous = self.level_select.currentText()
        values = list(dict.fromkeys(e.level for e in ALL_EXERCISES if e.library == self.library.currentText() and e.technique == self.technique.currentText()))
        self.level_select.blockSignals(True)
        self.level_select.clear()
        self.level_select.addItems(['All levels'] + values)
        if previous in values:
            self.level_select.setCurrentText(previous)
        self.level_select.blockSignals(False)
        self.populate()

    def populate(self, *_):
        self.filtered = [e for e in ALL_EXERCISES if e.library == self.library.currentText()
                         and e.technique == self.technique.currentText()
                         and (self.level_select.currentText() == 'All levels' or e.level == self.level_select.currentText())]
        self.exercise_select.blockSignals(True)
        self.exercise_select.clear()
        self.exercise_select.addItems([self.exercise_label(e) for e in self.filtered])
        self.exercise_select.blockSignals(False)
        self.show_exercise()

    def show_exercise(self, *_):
        index = self.exercise_select.currentIndex()
        if index < 0:
            return
        exercise = self.filtered[index]
        self.tab.set_exercise(exercise)
        self.title.setText(exercise.title)
        if isinstance(exercise, ImportedExercise):
            self.metadata.setText(f'{exercise.level}  ·  {exercise.author}  ·  Practice start: {exercise.bpm} BPM')
            pages = ', '.join(str(page) for page in exercise.source_pages)
            self.legend.setText(f'{exercise.source_name} · source page(s) {pages}. Original notation preserved. Set metronome beats to the score’s time signature.')
        else:
            rhythm = {2: 'Eighth notes', 3: 'Eighth-note triplets', 4: 'Sixteenth notes'}[exercise.subdivision]
            self.metadata.setText(f'{exercise.level}  ·  {rhythm}  ·  Start at {exercise.bpm} BPM')
            self.legend.setText(exercise.legend)
        self.source_button.setVisible(isinstance(exercise, ImportedExercise))
        self.tempo_button.setText(f'Set metronome to {exercise.bpm} BPM')
        self.tab.update()
        bpm = self.progress.tempos.get(exercise.key)
        self.achieved_tempo.setValue(bpm if bpm is not None else exercise.bpm)
        self.progress_status.setText(f'Saved achievement: {bpm} BPM' if bpm is not None else 'No achieved tempo saved for this exercise.')
        self.load_tempo_button.setEnabled(bpm is not None)

    def set_tempo(self):
        self.tempo_requested.emit(self.tab.exercise.bpm, self.tab.exercise.beats if isinstance(self.tab.exercise, ImportedExercise) else 4)

    def open_source(self):
        if isinstance(self.tab.exercise, ImportedExercise):
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(ASSET_ROOT / self.tab.exercise.source)))

    def exercise_label(self, exercise):
        bpm = self.progress.tempos.get(exercise.key)
        return exercise.title + (f'  ·  {bpm} BPM achieved' if bpm is not None else '')

    def save_achieved_tempo(self, bpm=None):
        if bpm is None:
            bpm = self.achieved_tempo.value()
        try:
            self.progress.save(self.tab.exercise.key, bpm)
        except (OSError, ValueError) as exc:
            self.progress_status.setText('Could not save tempo: ' + str(exc))
            return
        self.achieved_tempo.setValue(bpm)
        self.progress_status.setText(f'Saved achievement: {bpm} BPM')
        self.load_tempo_button.setEnabled(True)
        self.exercise_select.setItemText(self.exercise_select.currentIndex(), self.exercise_label(self.tab.exercise))

    def load_saved_tempo(self):
        bpm = self.progress.tempos.get(self.tab.exercise.key)
        if bpm is not None:
            self.tempo_requested.emit(bpm, self.tab.exercise.beats if isinstance(self.tab.exercise, ImportedExercise) else 4)
