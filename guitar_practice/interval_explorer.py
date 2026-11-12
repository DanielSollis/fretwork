from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QFrame, QPushButton, QCheckBox, QGridLayout

from guitar_practice.theory import STANDARD, TUNINGS, INTERVALS, note_name, fretboard_interval
from guitar_practice.theme import TEXT, MUTED, ACCENT, BORDER, FRET, STRING, DOT

# Light fills with darker matching outlines; text remains readable in every hue.
INTERVAL_COLORS = (
    ('#e4f2eb', '#237550'), ('#ffe4e6', '#b64c60'),
    ('#ffebd6', '#ad641c'), ('#fff2c7', '#96701b'),
    ('#f4f5c4', '#7a7c22'), ('#e5f4cf', '#5a832d'),
    ('#d1f2e9', '#278774'), ('#d7f0fa', '#2e7f9d'),
    ('#e0eaff', '#4d75b5'), ('#e8e2fc', '#7860ad'),
    ('#f3dffc', '#9a57b3'), ('#fce0ef', '#b3548b'),
)


class IntervalFretboard(QWidget):
    reference_changed = Signal()

    def __init__(self):
        super().__init__()
        self.tuning = STANDARD
        self.flats = False
        self.actual = False
        self.color_coded = False
        self.reference = None  # (low-to-high string index, fret)
        self.setMinimumSize(760, 380)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName('Interval fretboard. Click a note to choose a reference; arrow keys move the reference.')

    @property
    def reference_pitch(self):
        if self.reference is None:
            return None
        string, fret = self.reference
        return self.tuning[string] + fret

    def geometry_values(self):
        return 94, 56, (self.width() - 118) / 15, (self.height() - 102) / 5

    def position_at(self, point):
        x0, y0, fw, sh = self.geometry_values()
        x, y = point.x(), point.y()
        row = round((y - y0) / sh)
        if not 0 <= row < 6 or abs(y - (y0 + row * sh)) > min(24, sh * .46):
            return None
        if 43 <= x < x0:
            return 5 - row, 0
        if x0 <= x < x0 + 15 * fw:
            return 5 - row, int((x - x0) / fw) + 1
        return None

    def label_at(self, string, fret):
        pitch = self.tuning[string] + fret
        return note_name(pitch, self.flats) if self.reference is None else fretboard_interval(pitch - self.reference_pitch, self.actual)

    def colors_at(self, string, fret):
        if self.reference == (string, fret):
            return ACCENT, ACCENT
        if self.reference is None:
            return '#ffffff', BORDER
        delta = self.tuning[string] + fret - self.reference_pitch
        if self.color_coded:
            return INTERVAL_COLORS[(abs(delta) if self.actual else delta) % 12]
        return (DOT, ACCENT) if delta % 12 == 0 else ('#ffffff', BORDER)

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
            p.drawLine(int(x0 + fret * fw), int(y0 - 24), int(x0 + fret * fw), int(y0 + 5 * sh + 24))
        for string in range(6):
            y = y0 + (5 - string) * sh
            p.setPen(QPen(QColor(STRING), 1 + (5 - string) * .2))
            p.drawLine(int(x0), int(y), int(x0 + 15 * fw), int(y))
            p.setPen(QColor(MUTED))
            p.setFont(QFont('Segoe UI', 10))
            p.drawText(QRectF(0, y - 14, 36, 28), Qt.AlignmentFlag.AlignCenter, note_name(self.tuning[string], self.flats))
            for fret in range(16):
                cx = 65 if fret == 0 else x0 + (fret - .5) * fw
                selected = self.reference == (string, fret)
                pitch = self.tuning[string] + fret
                width = min(53, fw - 5)
                rect = QRectF(cx - width / 2, y - 21, width, 42)
                fill, border = self.colors_at(string, fret)
                p.setPen(QPen(QColor(border), 2 if selected else 1))
                p.setBrush(QColor(fill))
                p.drawRoundedRect(rect, 7, 7)
                p.setPen(QColor('#ffffff' if selected else TEXT))
                p.setFont(QFont('Segoe UI', 9, QFont.Weight.Bold))
                if self.reference is None:
                    p.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.label_at(string, fret))
                else:
                    p.drawText(QRectF(rect.x(), y - 20, width, 23), Qt.AlignmentFlag.AlignCenter, self.label_at(string, fret))
                    p.setFont(QFont('Segoe UI', 8))
                    p.setPen(QColor('#ffffff' if selected else MUTED))
                    p.drawText(QRectF(rect.x(), y + 2, width, 17), Qt.AlignmentFlag.AlignCenter, note_name(pitch, self.flats))
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            position = self.position_at(event.position())
            if position is not None:
                self.reference = position
                self.reference_changed.emit()
                self.update()

    def keyPressEvent(self, event):
        string, fret = self.reference if self.reference is not None else (0, 0)
        key = event.key()
        if key == Qt.Key.Key_Right:
            fret = min(15, fret + 1)
        elif key == Qt.Key.Key_Left:
            fret = max(0, fret - 1)
        elif key == Qt.Key.Key_Up:
            string = min(5, string + 1)
        elif key == Qt.Key.Key_Down:
            string = max(0, string - 1)
        else:
            return super().keyPressEvent(event)
        self.reference = string, fret
        self.reference_changed.emit()
        self.update()

    def mouseMoveEvent(self, event):
        position = self.position_at(event.position())
        if position is None:
            self.setToolTip('')
            return
        string, fret = position
        pitch = self.tuning[string] + fret
        text = f'{note_name(pitch, self.flats, True)} · string {6 - string} · ' + ('open' if fret == 0 else f'fret {fret}')
        if self.reference is not None:
            delta = pitch - self.reference_pitch
            distance = f'{abs(delta)} semitones ' + ('below' if delta < 0 else 'above') if delta else 'same pitch as'
            text += f'\n{self.label_at(string, fret)} · {distance} {note_name(self.reference_pitch, self.flats, True)}'
            if not self.actual:
                text += '\n' + INTERVALS[delta % 12][2] + ' (upward pitch class)'
        self.setToolTip(text)


class IntervalExplorer(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(18)
        heading = QLabel('See the distance between notes.')
        heading.setObjectName('headline')
        layout.addWidget(heading)
        layout.addWidget(QLabel('Click any note to make it your reference. Every position updates instantly.'))
        controls = QHBoxLayout()
        self.tuning_select = QComboBox()
        self.tuning_select.addItems(TUNINGS)
        self.mode_select = QComboBox()
        self.mode_select.addItems(['Pitch class · repeat each octave', 'Actual distance · direction & octaves'])
        controls.addWidget(self.tuning_select, 3)
        controls.addWidget(self.mode_select, 3)
        layout.addLayout(controls)
        panel = QFrame()
        panel.setObjectName('panel')
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 12)
        toolbar = QHBoxLayout()
        toolbar.addWidget(QLabel('INTERVAL MAP   /   OPEN STRINGS – FRET 15'))
        toolbar.addStretch()
        self.color_checkbox = QCheckBox('Color code intervals')
        self.color_checkbox.setToolTip('Use a different color for each interval after selecting a reference note.')
        toolbar.addWidget(self.color_checkbox)
        panel_layout.addLayout(toolbar)
        self.board = IntervalFretboard()
        panel_layout.addWidget(self.board)
        self.board_caption = QLabel()
        panel_layout.addWidget(self.board_caption)
        self.color_legend = QWidget()
        legend_layout = QGridLayout(self.color_legend)
        legend_layout.setContentsMargins(0, 4, 0, 4)
        for i, (fill, border) in enumerate(INTERVAL_COLORS):
            chip = QLabel(fretboard_interval(i))
            chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chip.setToolTip(INTERVALS[i][2])
            chip.setStyleSheet(f'background: {fill}; color: {TEXT}; border: 1px solid {border}; border-radius: 5px; padding: 4px; font-weight: 600;')
            legend_layout.addWidget(chip, i // 6, i % 6)
        panel_layout.addWidget(self.color_legend)
        layout.addWidget(panel)
        details = QFrame()
        details.setObjectName('panel')
        detail_layout = QVBoxLayout(details)
        detail_layout.setContentsMargins(22, 16, 22, 16)
        self.reference_label = QLabel()
        self.reference_label.setObjectName('scaleTitle')
        detail_layout.addWidget(self.reference_label)
        self.explanation = QLabel()
        self.explanation.setWordWrap(True)
        detail_layout.addWidget(self.explanation)
        clear = QPushButton('Clear reference')
        clear.clicked.connect(self.clear_reference)
        detail_layout.addWidget(clear, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(details)
        legend = QLabel('O = unison   ·   M = major   ·   m = minor   ·   A4 = tritone (also called d5)\nm2 minor 2nd · M2 major 2nd · m3 minor 3rd · M3 major 3rd · 4 perfect fourth · 5 perfect fifth · m6 minor 6th · M6 major 6th · m7 minor 7th · M7 major 7th')
        legend.setWordWrap(True)
        layout.addWidget(legend)
        layout.addStretch()
        self.tuning_select.currentIndexChanged.connect(self.refresh)
        self.mode_select.currentIndexChanged.connect(self.refresh)
        self.color_checkbox.toggled.connect(self.refresh)
        self.board.reference_changed.connect(self.refresh)
        self.refresh()

    def clear_reference(self):
        self.board.reference = None
        self.refresh()

    def refresh(self, *_):
        self.board.tuning = TUNINGS[self.tuning_select.currentText()]
        self.board.flats = False
        self.board.actual = self.mode_select.currentIndex() == 1
        self.board.color_coded = self.color_checkbox.isChecked()
        self.color_legend.setVisible(self.board.color_coded)
        self.board_caption.setText('Dark green = selected reference   ·   Colors follow interval labels and repeat each octave   ·   Hover for pitch and distance' if self.board.color_coded else 'Dark green = selected reference   ·   Pale green = same note in any octave   ·   Hover for pitch and distance')
        if self.board.reference is None:
            self.reference_label.setText('Choose a reference note')
        else:
            string, fret = self.board.reference
            self.reference_label.setText('Reference: ' + note_name(self.board.reference_pitch, self.board.flats, True) + f' · string {6 - string} · ' + ('open' if fret == 0 else f'fret {fret}'))
        self.explanation.setText('Actual distance includes octaves: ↑ goes higher, ↓ goes lower. P8 is an octave, P15 is two octaves.' if self.board.actual else 'Pitch-class intervals count upward from the reference and repeat every octave. O marks the same note name. Hover to see the actual semitone distance above or below.')
        self.board.update()
