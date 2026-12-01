"""Pitch-set chord identification, independent of the desktop interface."""
from dataclasses import dataclass

SHARPS = ('C', 'C♯', 'D', 'D♯', 'E', 'F', 'F♯', 'G', 'G♯', 'A', 'A♯', 'B')
FLATS = ('C', 'D♭', 'D', 'E♭', 'E', 'F', 'G♭', 'G', 'A♭', 'A', 'B♭', 'B')
INTERVALS = (('P', 1, 'Perfect unison'), ('m', 2, 'Minor second'),
             ('M', 2, 'Major second'), ('m', 3, 'Minor third'),
             ('M', 3, 'Major third'), ('P', 4, 'Perfect fourth'),
             ('A', 4, 'Tritone (augmented fourth / diminished fifth)'),
             ('P', 5, 'Perfect fifth'), ('m', 6, 'Minor sixth'),
             ('M', 6, 'Major sixth'), ('m', 7, 'Minor seventh'),
             ('M', 7, 'Major seventh'))


def fretboard_interval(semitones, actual=False):
    """Upward pitch-class intervals, or signed distances with compound numbers."""
    value = abs(semitones) if actual else semitones % 12
    octaves, remainder = divmod(value, 12)
    quality, degree, _ = INTERVALS[remainder]
    prefix = ('↓' if semitones < 0 else '↑') if actual and semitones else ''
    number = degree + 7 * octaves
    label = 'O' if quality == 'P' and number == 1 else str(number) if quality == 'P' and number in (4, 5) else quality + str(number)
    return prefix + label

TUNINGS = {
    'Standard · E A D G B E': (40, 45, 50, 55, 59, 64),
    'Drop D · D A D G B E': (38, 45, 50, 55, 59, 64),
    'Half step down · D♯ G♯ C♯ F♯ A♯ D♯': (39, 44, 49, 54, 58, 63),
    'DADGAD · D A D G A D': (38, 45, 50, 55, 57, 62),
    'Open G · D G D G B D': (38, 43, 50, 55, 59, 62),
    'Open D · D A D F♯ A D': (38, 45, 50, 54, 57, 62),
}
STANDARD = next(iter(TUNINGS.values()))

# Scale degrees are written within one octave, independent of chord extensions.
SCALES = {
    'Major (Ionian)': ((0, 2, 4, 5, 7, 9, 11), ('1', '2', '3', '4', '5', '6', '7')),
    'Natural minor (Aeolian)': ((0, 2, 3, 5, 7, 8, 10), ('1', '2', '♭3', '4', '5', '♭6', '♭7')),
    'Major pentatonic': ((0, 2, 4, 7, 9), ('1', '2', '3', '5', '6')),
    'Minor pentatonic': ((0, 3, 5, 7, 10), ('1', '♭3', '4', '5', '♭7')),
    'Blues': ((0, 3, 5, 6, 7, 10), ('1', '♭3', '4', '♭5', '5', '♭7')),
    'Harmonic minor': ((0, 2, 3, 5, 7, 8, 11), ('1', '2', '♭3', '4', '5', '♭6', '7')),
    'Melodic minor (ascending)': ((0, 2, 3, 5, 7, 9, 11), ('1', '2', '♭3', '4', '5', '6', '7')),
    'Dorian': ((0, 2, 3, 5, 7, 9, 10), ('1', '2', '♭3', '4', '5', '6', '♭7')),
    'Phrygian': ((0, 1, 3, 5, 7, 8, 10), ('1', '♭2', '♭3', '4', '5', '♭6', '♭7')),
    'Phrygian dominant': ((0, 1, 4, 5, 7, 8, 10), ('1', '♭2', '3', '4', '5', '♭6', '♭7')),
    'Lydian': ((0, 2, 4, 6, 7, 9, 11), ('1', '2', '3', '♯4', '5', '6', '7')),
    'Mixolydian': ((0, 2, 4, 5, 7, 9, 10), ('1', '2', '3', '4', '5', '6', '♭7')),
    'Locrian': ((0, 1, 3, 5, 6, 8, 10), ('1', '♭2', '♭3', '4', '♭5', '♭6', '♭7')),
    'Whole tone': ((0, 2, 4, 6, 8, 10), ('1', '2', '3', '♯4', '♯5', '♭7')),
    'Diminished (whole–half)': ((0, 2, 3, 5, 6, 8, 9, 11), ('1', '2', '♭3', '4', '♭5', '♭6', '6', '7')),
    'Diminished (half–whole)': ((0, 1, 3, 4, 6, 7, 9, 10), ('1', '♭2', '♭3', '3', '♭5', '5', '6', '♭7')),
    'Chromatic': (tuple(range(12)), ('1', '♭2', '2', '♭3', '3', '4', '♭5', '5', '♭6', '6', '♭7', '7')),
}


def scale_positions(root, scale, tuning=STANDARD, max_fret=15):
    """All sounding scale positions on strings 0–5 through max_fret."""
    intervals, degrees = SCALES[scale]
    degree_map = dict(zip(intervals, degrees))
    return [(string, fret, pitch + fret, degree_map[(pitch + fret - root) % 12])
            for string, pitch in enumerate(tuning) for fret in range(max_fret + 1)
            if (pitch + fret - root) % 12 in degree_map]

PRESETS = {
    'C major': (-1, 3, 2, 0, 1, 0), 'G major': (3, 2, 0, 0, 0, 3),
    'D major': (-1, -1, 0, 2, 3, 2), 'A minor': (-1, 0, 2, 2, 1, 0),
    'E minor': (0, 2, 2, 0, 0, 0), 'F major': (1, 3, 3, 2, 1, 1),
    'Cmaj7': (-1, 3, 2, 0, 0, 0), 'D7': (-1, -1, 0, 2, 1, 2),
    'Am7': (-1, 0, 2, 0, 1, 0), 'G/B': (-1, 2, 0, 0, 3, 3),
}
# Suffix, description, semitones from root. Only complete pitch sets match,
# with the explicitly labeled omitted-fifth exception below.
TEMPLATES = [
    ('', 'Major', (0, 4, 7)), ('m', 'Minor', (0, 3, 7)),
    ('5', 'Power chord', (0, 7)), ('dim', 'Diminished', (0, 3, 6)),
    ('aug', 'Augmented', (0, 4, 8)), ('sus2', 'Suspended second', (0, 2, 7)),
    ('sus4', 'Suspended fourth', (0, 5, 7)),
    ('7', 'Dominant seventh', (0, 4, 7, 10)), ('maj7', 'Major seventh', (0, 4, 7, 11)),
    ('m7', 'Minor seventh', (0, 3, 7, 10)), ('m(maj7)', 'Minor major seventh', (0, 3, 7, 11)),
    ('m7♭5', 'Half diminished', (0, 3, 6, 10)), ('dim7', 'Diminished seventh', (0, 3, 6, 9)),
    ('6', 'Major sixth', (0, 4, 7, 9)), ('m6', 'Minor sixth', (0, 3, 7, 9)),
    ('add9', 'Added ninth', (0, 2, 4, 7)), ('m(add9)', 'Minor added ninth', (0, 2, 3, 7)),
    ('add11', 'Added eleventh', (0, 4, 5, 7)), ('m(add11)', 'Minor added eleventh', (0, 3, 5, 7)),
    ('7sus4', 'Dominant suspended fourth', (0, 5, 7, 10)),
    ('7sus2', 'Dominant suspended second', (0, 2, 7, 10)),
    ('9', 'Dominant ninth', (0, 2, 4, 7, 10)), ('maj9', 'Major ninth', (0, 2, 4, 7, 11)),
    ('m9', 'Minor ninth', (0, 2, 3, 7, 10)), ('6/9', 'Sixth / ninth', (0, 2, 4, 7, 9)),
    ('m6/9', 'Minor sixth / ninth', (0, 2, 3, 7, 9)),
    ('11', 'Dominant eleventh', (0, 2, 4, 5, 7, 10)),
    ('m11', 'Minor eleventh', (0, 2, 3, 5, 7, 10)),
    ('13', 'Dominant thirteenth', (0, 2, 4, 7, 9, 10)),
    ('maj13', 'Major thirteenth', (0, 2, 4, 7, 9, 11)),
    ('m13', 'Minor thirteenth', (0, 2, 3, 7, 9, 10)),
    ('7♭9', 'Dominant flat ninth', (0, 1, 4, 7, 10)),
    ('7♯9', 'Dominant sharp ninth', (0, 3, 4, 7, 10)),
    ('7♯5', 'Dominant sharp fifth', (0, 4, 8, 10)),
    ('7♭5', 'Dominant flat fifth', (0, 4, 6, 10)),
    ('maj7♯11', 'Major seventh sharp eleventh', (0, 4, 6, 7, 11)),
    ('9sus4', 'Dominant ninth suspended fourth', (0, 2, 5, 7, 10)),
]

def note_name(midi, flats=False, octave=False):
    name = (FLATS if flats else SHARPS)[midi % 12]
    return name + (str(midi // 12 - 1) if octave else '')

def sounding_notes(frets, tuning=STANDARD):
    return [pitch + fret for pitch, fret in zip(tuning, frets) if fret >= 0]

def interval_name(semitones, intervals=()):
    value = semitones % 12
    names = {0: '1', 1: '♭9', 2: '9' if 3 in intervals or 4 in intervals else '2',
             3: '♯9' if 4 in intervals else '♭3', 4: '3', 5: '11' if 3 in intervals or 4 in intervals else '4',
             6: '♯11' if 7 in intervals else '♭5', 7: '5', 8: '♯5' if 4 in intervals and 7 not in intervals else '♭13',
             9: '♭♭7' if set(intervals) == {0, 3, 6, 9} else '13' if 10 in intervals or 11 in intervals else '6', 10: '♭7', 11: '7'}
    return names[value]

@dataclass(frozen=True)
class Chord:
    root: int
    bass: int
    suffix: str
    description: str
    intervals: tuple
    omitted_fifth: bool = False
    additions: tuple = ()
    omissions: tuple = ()
    generated: bool = False

    @property
    def sounding_intervals(self):
        return (set(self.intervals) | set(self.additions)) - set(self.omissions) - ({7} if self.omitted_fifth else set())

    def name(self, flats=False):
        name = note_name(self.root, flats) + self.suffix
        if self.omitted_fifth:
            name += '(no5)'
        if self.root != self.bass:
            name += '/' + note_name(self.bass, flats)
        return name

def analyze(notes):
    if not notes:
        return []
    pcs, bass = set(n % 12 for n in notes), min(notes) % 12
    matches = []
    for root in sorted(pcs):
        relative = {(p - root) % 12 for p in pcs}
        for order, (suffix, description, intervals) in enumerate(TEMPLATES):
            expected = set(intervals)
            omitted = len(expected) >= 4 and 7 in expected and relative == expected - {7}
            if relative == expected or omitted:
                chord = Chord(root, bass, suffix, description, intervals, omitted)
                matches.append(((omitted, root != bass, order), chord))
    if matches:
        return [chord for _, chord in sorted(matches, key=lambda item: item[0])]
    if len(pcs) == 1:
        return [Chord(bass, bass, '', 'Single note', (0,))]
    return describe_chords(pcs, bass)


def describe_chords(pcs, bass):
    """Describe any pitch set by explicit changes to familiar chord formulas.

    Every addition and omission is accounted for; no unplayed note is silently
    assumed. Favor fewer changes and preserve thirds over optional fifths.
    """
    candidates = []
    for root in sorted(pcs):
        relative = {(pitch - root) % 12 for pitch in pcs}
        readings = []
        for order, (suffix, description, intervals) in enumerate(TEMPLATES):
            additions = relative - set(intervals)
            omissions = set(intervals) - relative
            if suffix == '5' and 7 in omissions:
                continue
            if omissions & {6, 8} and additions & {6, 7, 8}:
                continue
            if omissions & {10, 11} and additions & {10, 11}:
                continue
            extra_names = {1: '♭9', 2: '9', 3: '♯9' if 4 in intervals else '♭3',
                           4: '3', 5: '11', 6: '♯11' if 7 in relative else '♭5',
                           7: '5', 8: '♭13' if 7 in relative else '♯5',
                           9: '13' if 10 in intervals or 11 in intervals else '6',
                           10: '♭7', 11: 'maj7'}
            omit_names = {1: '9', 2: '2' if 'sus2' in suffix else '9',
                          3: '9' if 4 in intervals else '3', 4: '3',
                          5: '4' if 'sus4' in suffix else '11',
                          6: '11' if 7 in intervals else '5', 7: '5', 8: '5',
                          9: '7' if suffix == 'dim7' else '13' if '13' in suffix else '6', 10: '7', 11: '7'}
            if any(omit_names[n] == '9' for n in omissions) and additions & ({1, 2, 3} if 4 in relative else {1, 2}):
                continue
            changes = ['add' + extra_names[n] for n in sorted(additions)]
            # An altered fifth replaces the perfect fifth, rather than adding
            # a fifth and then contradicting it with a no5 marker.
            altered_fifth = 7 in omissions and bool(additions & {6, 8})
            if altered_fifth:
                replacement = 6 if 6 in additions else 8
                changes[sorted(additions).index(replacement)] = '♭5' if replacement == 6 else '♯5'
            changes += ['no' + omit_names[n] for n in sorted(omissions) if not (n == 7 and altered_fifth)]
            label = suffix + '(' + ','.join(changes) + ')'
            score = sum(.65 if n == 7 else 3.5 if n in (3, 4) else 2.5 for n in omissions)
            score += 1.8 * len(additions) + .015 * order + (.35 if root != bass else 0)
            chord = Chord(root, bass, label, description + ' · explicit additions / omissions',
                          intervals, additions=tuple(sorted(additions)), omissions=tuple(sorted(omissions)), generated=True)
            readings.append((score, chord))
        candidates.append(min(readings, key=lambda item: item[0]))
    return [chord for _, chord in sorted(candidates, key=lambda item: item[0])]
