"""Chord tones and compact guitar voicings for the scale map."""
from functools import lru_cache
from itertools import product
from guitar_practice.theory import SCALES

CHORD_TYPES = {
    'Major': ('', (0, 4, 7)), 'Minor': ('m', (0, 3, 7)),
    'sus2': ('sus2', (0, 2, 7)), 'sus4': ('sus4', (0, 5, 7)),
    'Diminished': ('dim', (0, 3, 6)), 'Augmented': ('aug', (0, 4, 8)),
    'Power chord': ('5', (0, 7)), 'Dominant 7': ('7', (0, 4, 7, 10)),
    'Major 7': ('maj7', (0, 4, 7, 11)), 'Minor 7': ('m7', (0, 3, 7, 10)),
    'Half-diminished 7': ('m7♭5', (0, 3, 6, 10)),
    'Diminished 7': ('dim7', (0, 3, 6, 9)),
    'Minor major 7': ('m(maj7)', (0, 3, 7, 11)),
    'Augmented major 7': ('maj7♯5', (0, 4, 8, 11)),
    'Augmented 7': ('7♯5', (0, 4, 8, 10)),
}


def scale_chord_choices(root, scale):
    """Harmonize seven-note scales in thirds; otherwise list fitting triads/7ths.

    Pentatonic and symmetrical scales do not have seven diatonic degrees, so
    their chords are filtered by membership rather than skipping scale notes.
    """
    steps = SCALES[scale][0]
    pitches = {(root + n) % 12 for n in steps}
    choices = []
    types = {name: intervals for name, (_, intervals) in CHORD_TYPES.items()
             if name not in ('sus2', 'sus4', 'Power chord')}
    for index, step in enumerate(steps):
        chord_root = (root + step) % 12
        if len(steps) == 7:
            stacks = [tuple(sorted((steps[(index + offset) % 7] - step) % 12
                                   for offset in range(0, size * 2, 2)))
                      for size in (3, 4)]
            qualities = tuple(name for stack in stacks for name, intervals in types.items()
                              if intervals == stack)
        else:
            qualities = tuple(name for name, intervals in types.items()
                              if {(chord_root + n) % 12 for n in intervals} <= pitches)
        if qualities:
            choices.append((chord_root, qualities))
    return tuple(choices)


def chord_degree(root, scale, chord_root, quality):
    """Roman numeral relative to the tonic, with chord-quality symbols."""
    steps, degrees = SCALES[scale]
    degree = degrees[steps.index((chord_root - root) % 12)]
    numeral = ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII')[int(degree[-1]) - 1]
    if quality in ('Minor', 'Diminished', 'Minor 7', 'Half-diminished 7',
                   'Diminished 7', 'Minor major 7'):
        numeral = numeral.lower()
    ending = {'Major': '', 'Minor': '', 'Diminished': '°', 'Augmented': '+',
              'Dominant 7': '7', 'Major 7': 'maj7', 'Minor 7': '7',
              'Half-diminished 7': 'ø7', 'Diminished 7': '°7',
              'Minor major 7': '(maj7)', 'Augmented major 7': 'maj7♯5',
              'Augmented 7': '7♯5'}[quality]
    return degree[:-1] + numeral + ending


def finger_count(frets):
    fretted = [(s, f) for s, f in enumerate(frets) if f > 0]
    if not fretted:
        return 0
    lowest = min(f for _, f in fretted)
    barre = [s for s, f in fretted if f == lowest]
    # A barre cannot cross a sounding open string.
    can_barre = all(frets[s] != 0 for s in range(min(barre), max(barre) + 1))
    return len(fretted) - (len(barre) - 1 if can_barre else 0)


@lru_cache(maxsize=192)
def chord_voicings(root, quality, tuning, max_fret=15):
    """Exact chord-tone voicings in four-fret windows, with open strings allowed.

    Keep a few practical choices per position; root-bass, low-fret voicings come
    first. Muted strings are -1. A voicing uses at most four fretting fingers,
    allowing one barre at its lowest fretted position.
    """
    pitches = {(root + n) % 12 for n in CHORD_TYPES[quality][1]}
    results = set()

    def score(frets):
        notes = [pitch + f for pitch, f in zip(tuning, frets) if f >= 0]
        positive = [f for f in frets if f > 0]
        sounding = [s for s, f in enumerate(frets) if f >= 0]
        inner_mutes = frets[min(sounding):max(sounding) + 1].count(-1)
        return (min(notes) % 12 != root % 12, len(notes) < min(4, len(pitches) + 1), inner_mutes, max(frets), -len(notes),
                max(positive) - min(positive) if positive else 0, finger_count(frets), frets)

    for start in range(max_fret - 2):
        window = set(range(max(1, start), min(max_fret, start + 3) + 1)) | {0}
        choices = [(-1,) + tuple(f for f in sorted(window) if (pitch + f) % 12 in pitches) for pitch in tuning]
        candidates = []
        for frets in product(*choices):
            notes = [pitch + f for pitch, f in zip(tuning, frets) if f >= 0]
            if len(notes) < len(pitches) or {n % 12 for n in notes} != pitches or finger_count(frets) > 4:
                continue
            candidates.append(frets)
        results.update(sorted(candidates, key=score)[:4])
    return tuple(sorted(results, key=score))
