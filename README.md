# Fretwork

A native Windows guitar practice app. The chord, scale, interval, and exercise
tools run offline. Songs displays online Songsterr tabs inside the desktop app.

The app uses a white theme. **Chord lab**, **Scale explorer**, **Intervals**,
**Exercises**, **Songs**, and **Chord progressions** are separate tabs.

## Songs

Paste a Songsterr tab URL and click **Add song**. The song is saved in a local
library and opens in Songsterr's official online viewer inside Fretwork. Select
another saved song to switch tabs. Zoom, reload, and **Open in browser** controls
are available above the viewer. Songsterr controls its notation, playback, and
any account / subscription features; Fretwork does not download an offline score
or bypass Songsterr restrictions. Internet is required to display and play songs.

Duplicate URLs for the same song select the existing entry. The displayed song
title and artist update from Songsterr when the page loads. The library groups
songs under band headings and sorts titles alphabetically within each band.
Band headings start collapsed. Click a heading or its arrow to show or hide its
songs. Adding a song opens its band; other bands keep their current state.
Songs without an artist appear under **Unknown band** until their page loads.
Track-specific URLs such as `s296t1` keep their selected track. Songs remain saved
between sessions in `%LOCALAPPDATA%\Fretwork\songs.json`; the viewer stores its
site data separately in `songsterr_browser`. **Remove selected song** removes the
saved link. The shared metronome stays available across all six tabs.

The viewer uses a persistent browser profile, retaining site cookies and login
sessions between launches. Songsterr may still require its own CAPTCHA checks;
complete them manually, or use **Open in browser** to use your regular browser's
separate session. Fretwork does not bypass site verification.

## Exercises

The **Library** selector contains the supplied **10 Levels** and **1 Min Workout**
PDF collections. Choose a technique and use **Level**
to filter to a specific difficulty. The imported collections contain 45 separate
level exercises: levels 1–10 for alternate picking, sweep picking, and tapping,
plus levels 1–5 for each technique's one-minute workout. The identical duplicate
alternate-picking PDF is included only once.

**Standard exercises** contains the 1-2-3-4 alternate-picking drill (all six
strings ascending and descending) and **The Punisher — Ben Eller**. The Punisher
preserves all three pages of the creator's original tab, publicly attached to
[Ben Eller's post](https://www.patreon.com/BenEllerGuitars/posts/punisher-best-158077599).
Both exercises work offline and have independent achieved-tempo records.

Imported levels display the original notation, including rhythms, picking marks,
slides, legato, and page continuations. Each level has its own saved achieved BPM.
**Open full PDF** opens the original supplied document. The 60 BPM practice preset
is independent of the printed score tempo; the imported score's time signature
is preserved visually, and the metronome's beats-per-bar setting stays unchanged
when loading an imported exercise's tempo. Set that control to the meter you want
to practice. Imported notation, source PDFs, and level metadata are bundled in
`assets/practices/` so they also work offline in the executable.

**Set metronome** loads the practice BPM without starting playback. The standard
1-2-3-4 drill sets four beats per bar; The Punisher sets five beats per bar to
match its printed 5/4 meter and 75 BPM tempo. The Bradley Hall collections keep
your existing meter setting. The shared metronome remains available below the exercise.
Enter an **Achieved tempo** and click **Save tempo**, or use **Save current
metronome** to capture the metronome's current BPM. Each drill keeps its own
saved value, shown in the exercise list and restored after restarting. **Use saved
tempo** loads that achievement into the metronome without starting it. Saving
again replaces that drill's previous value. Progress is stored separately from
chord shapes in `%LOCALAPPDATA%\Fretwork\exercise_progress.json`.

Loop the phrase cleanly before increasing tempo; the tempos are starting points,
rather than speed targets. The PDF libraries contain the supplied Bradley Hall material.

## Intervals

Click any note (including an open string) to set a reference. Every position on
the fretboard immediately shows its interval, with the note name beneath it.
Dark green marks the selected position; pale green marks its pitch class in
every octave. The default mode counts upward by pitch class and repeats every
octave. **Actual distance** includes direction and compound intervals: ↑P8 means
an octave higher, ↓4 means a perfect fourth lower. O = unison, M = major,
m = minor, and A4 is the tritone (enharmonically d5).

Hover any position for its pitch, string, fret, and signed semitone distance.
Enable **Color code intervals** to give each interval a distinct color with a
matching legend. Colors repeat each octave; the selected reference stays dark
green. Uncheck it to restore the plain view. All note names use sharps.

Use the tuning selector as needed; a tuning change keeps the
reference position selected and updates its pitch. Arrow keys move the selected
reference. **Clear reference** restores note names across the fretboard. The
shared metronome continues to work on all six tabs.

## Metronome

The shared bar at the bottom stays visible and keeps playing when switching tabs.
Set **30–300 BPM**, choose **1–12 beats per bar**, enable **Accent first** for a
higher downbeat click, and adjust the independent volume. Click **Start** / **Stop**
to control playback. Tempo and meter can be changed while playing. Beat timing is
scheduled in the audio stream, and chord playback uses a separate audio channel
so you can hear chords over the metronome. Closing the app stops the metronome.

## Run

Double-click **dist/Fretwork.exe**. No server or Python installation is required.
Keep the **dist/_internal** folder beside the executable. Libraries stay in this
folder so launching Fretwork does not unpack them into a temporary directory.
Songs needs internet; the other tools work offline. Windows may show an unknown publisher message
because this development build is not code-signed.

## Chord lab

- Click frets 1–15 to select one note per string. Click a selected fret again to mute.
- The left marker shows a note only for open strings, or **×** when muted.
  Fretted strings show their note only at the selected fret. Click the open
  position to open the string; click its open-note marker to mute it.
  The high E string is at the top; the shape readout runs low to high.
- Notes always appear on the selected frets, with each sounding string's interval
  in a column to the right. O marks the root; muted strings have no interval label.
  Filled green dots mark the root. Select another chord reading to explore an
  alternate root; the interval column updates with it.
- **Hear chord** plays a synthesized strum through the default Windows output.
- Transpose the complete shape with the semitone buttons. Moves outside frets
  0–15 are blocked, including moves below an open string.
- Choose from six tunings. Frets remain in place when changing tuning; pitches
  and chord names update. Built-in example shapes load standard tuning.
- Save named shapes with their tuning, then select **Load saved** or double-click
  an entry. Saved shapes live in `%LOCALAPPDATA%\Fretwork\shapes.json`.
- Focus the fretboard to use left/right arrows for fret changes, up/down arrows
  to select a string, and **X** to mute the selected string.

The analyzer prefers familiar chord names from a curated vocabulary. For other
pitch combinations it constructs descriptive names by adding tones and explicitly
omitting unplayed tones from a familiar formula, with alternate root readings.
Every nonempty shape receives a name; a single pitch is labeled as a single note.
Inversions use the actual lowest sounding pitch. The engine does not silently
assume missing roots or other notes. Unusual voicings can have long, context-dependent
names; hover a name for its full text. Note labels use sharp pitch-class spellings,
rather than full contextual notation.

## Scale explorer

Choose any of 12 roots, a scale, and a tuning to see every matching note from
open strings through fret 15 on a dedicated fretboard. Filled green circles
mark roots; pale green circles mark other scale tones. Switch between note names
and scale degrees, and hover a note to inspect its octave,
string, fret, and degree. The card below shows the notes and degree formula.

Click **Save scale** to name a favorite containing the current root, scale and
tuning. Select a favorite and click **Load saved**, or double-click it, to restore
all three together. **Remove** deletes the selected favorite. Saved scales persist
between launches in `%LOCALAPPDATA%\Fretwork\scales.json`, independently of saved
chords and exercise progress.

Includes major, natural minor, major/minor pentatonic, blues, harmonic minor,
ascending melodic minor, Dorian, Phrygian, Phrygian dominant, Lydian, Mixolydian, Locrian, whole tone,
whole–half diminished, half–whole diminished, and chromatic. Melodic minor uses the ascending form throughout the map. Scale
and chord tuning selectors are independent. Accidentals use sharp pitch-class
spelling, so theoretical spellings such as E♯ may be displayed as F.

Enable **Highlight scale box** and use the **← / →** buttons to cycle through
patterns. The arrows sit together, followed by the current pattern name. Pentatonic and blues scales
have the five connected boxes; major pentatonic uses the relative minor's box
numbering. Seven-note scales have seven **three-notes-per-string** patterns;
diminished scales have eight **four-notes-per-string** patterns, identified by
their starting degree. Selected notes retain their green styling;
other scale notes fade. The neck extends beyond fret 15 when necessary.
Patterns entirely above fret 12 are moved down an octave. These movable shapes
support Standard, Half step down, and Drop D tunings; other tunings retain the full scale
map. Whole tone and chromatic do not have supplied box patterns.

Drop D shapes preserve the upper five strings and move the sixth-string notes
two frets higher to compensate for the lower tuning.

Enable **Show chord**, then pick a chord from the single list, ordered by scale
degree with Roman numerals (for example, **I · C**, **ii · Dm**, or **V7 · G7**).
Seven-note scales show each degree's triad followed by its seventh chord,
built by stacking thirds within the scale. Other scales, such as pentatonic and
diminished, show triads and seventh chords whose notes fit, ordered by degree;
these do not assume seven-note harmonization. Suspended and power chords are
excluded from this list. Choices update when the scale or key changes.
**Chord notes** marks its tones across the scale map in blue.
**Playable shapes** shows one compact voicing at a time; use the adjacent
arrows to move through shapes. Frets are listed string 6 to string 1, with × for muted
strings. Shapes use the selected tuning, including Drop D, and inversions show
their bass note. Other scale notes remain faded for context. **Show chord** and
**Highlight scale box** are mutually exclusive: enabling either turns the other
off. Both can also be turned off to show the full scale.

## Chord progressions

Choose a key, Major or Minor mode, and a common Roman-numeral progression.
The chord names update with the key. Click a chord to see its standard-tuning
shape, notes and intervals. **Hear chord** plays the selected chord; **Open in
Chord lab** loads its shape into Chord lab, where it can be edited or saved.
Minor progressions with an uppercase V use a major dominant chord with the
raised seventh. The shared metronome stays available on this tab.

## Develop and build

Requires Python 3.12 on Windows:

```powershell
python -m pip install -r requirements.txt
python main.py
python -m unittest discover -s tests -v
.\build.ps1
```

The build script creates a windowed executable at `dist/Fretwork.exe` with its
dependencies in `dist/_internal`. It verifies the app and embedded browser before
updating the installed copy, keeping the executable path stable for shortcuts.
It uses `.venv-build/Scripts/python.exe` when that local build environment exists,
and otherwise uses `python` from PATH.
PySide6 / Qt licensing notices are included alongside the build
in `dist/THIRD_PARTY_NOTICES.md` and `dist/licenses/`.

Inspired by the interaction of the [Oolimo chord analyzer](https://www.oolimo.com/en/guitar-chords/analyze).
The interface, chord engine, and synthesized audio are independently implemented.
