"""Common movable scale patterns."""
from dataclasses import dataclass

from guitar_practice.theory import SCALES, STANDARD


@dataclass(frozen=True)
class ScaleBox:
    label: str
    positions: frozenset


# Five minor-pentatonic boxes, low E to high E, relative to the low-E tonic.
PENTATONIC_BOXES = (
    ((0, 3), (0, 2), (0, 2), (0, 2), (0, 3), (0, 3)),
    ((3, 5), (2, 5), (2, 5), (2, 4), (3, 5), (3, 5)),
    ((5, 7), (5, 7), (5, 7), (4, 7), (5, 8), (5, 7)),
    ((7, 10), (7, 10), (7, 9), (7, 9), (8, 10), (7, 10)),
    ((10, 12), (10, 12), (9, 12), (9, 12), (10, 12), (10, 12)),
)


def common_scale_boxes(root, scale, tuning=STANDARD):
    """Movable pentatonic/blues boxes, 3NPS scales and 4NPS diminished patterns.

    Major pentatonic shares its relative minor's box numbering. Whole patterns
    above the twelfth fret move down an octave to fit the displayed neck.
    """
    spacing = tuple(p - tuning[0] for p in tuning)
    if spacing == (0, 7, 12, 17, 21, 26):
        # Preserve each note's pitch when the sixth string drops two semitones.
        standard_tuning = (tuning[0] + 2,) + tuple(tuning[1:])
        return tuple(ScaleBox(box.label, frozenset((s, f + 2 if s == 0 else f) for s, f in box.positions))
                     for box in common_scale_boxes(root, scale, standard_tuning))
    if spacing != (0, 5, 10, 15, 19, 24):
        return ()
    intervals, degrees = SCALES[scale]
    pitch_set = {(root + n) % 12 for n in intervals}
    boxes = []
    if scale in ('Major pentatonic', 'Minor pentatonic', 'Blues'):
        minor_root = (root + 9) % 12 if scale == 'Major pentatonic' else root
        base = (minor_root - tuning[0]) % 12
        for index, ranges in enumerate(PENTATONIC_BOXES):
            positions = {(s, base + f) for s, (lo, hi) in enumerate(ranges)
                         for f in range(lo, hi + 1) if (tuning[s] + base + f) % 12 in pitch_set}
            boxes.append(ScaleBox(f'Box {index + 1}', frozenset(positions)))
    elif len(intervals) in (7, 8):
        notes_per_string = 3 if len(intervals) == 7 else 4
        base = (root - tuning[0]) % 12
        for degree, offset in zip(degrees, intervals):
            previous = tuning[0] + base + offset - 1
            positions = set()
            for string, pitch in enumerate(tuning):
                candidates = [f for f in range(40) if pitch + f > previous and (pitch + f) % 12 in pitch_set][:notes_per_string]
                positions.update((string, f) for f in candidates)
                previous = pitch + candidates[-1]
            boxes.append(ScaleBox(f'{notes_per_string} notes/string · starts on {degree}', frozenset(positions)))
    result = []
    for box in boxes:
        shift = 12 if min(f for _, f in box.positions) >= 12 else 0
        result.append(ScaleBox(box.label, frozenset((s, f - shift) for s, f in box.positions)))
    return tuple(result)
