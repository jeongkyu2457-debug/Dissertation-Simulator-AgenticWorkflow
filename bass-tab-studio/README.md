# Bass Tab Studio

A single-file web app that makes vertical bass practice videos: performance clip on top, scrolling tab in the middle, glowing fretboard and practice tips below. Open `index.html` in a current Chrome, Edge or Safari; there is no build step.

## Use

1. Load a video or audio file (optional; without one, the built-in bass sound plays the tab).
2. Set BPM and the time of the first beat, or tap the tempo.
3. Write the tab as text, click the fretboard to enter notes, or generate a draft from the audio and correct it.
4. Practise with slow-down, A-B loop and metronome, then export the video.

## Windows version

`desktop/` holds the installable version, which adds bass separation: it extracts the bass from a full mix, drafts the tab from it, and can play the bass alone or the backing without it. Everything runs on the user's computer.

- A YouTube link opens in YouTube's own embedded player and drives the tab and fretboard. Nothing is downloaded, so automatic drafts and video export need a media file instead. A tab drafted from a file can be kept and used with the link.
- `app.py` serves the page on 127.0.0.1 only and opens it in an Edge window; `separator.py` runs the ONNX models.
- `build_installer.sh WORK_DIR` builds the setup file on Linux. The GitHub workflow builds it and tests install, separation, export and uninstall on Windows.
- The setup file is not code-signed. See `desktop/THIRD_PARTY.txt` for components and model terms.

## Tab format

| Line | Meaning |
|---|---|
| `0 0.5 A8` | beat, length in beats, string + fret (first beat is 0) |
| `2 1 D3+G5` | two notes together |
| `3 0.25 Dx` | muted note |
| `>4 Chorus` | section name from beat 4 |
| `#4 Kicker \| Title \| Body` | practice tip from beat 4 |

## Limits

- Automatic drafts follow one note at a time. Isolated bass works best; full mixes, chords and muted notes need manual correction.
- Export runs in real time with the page visible. The format is MP4 where the browser can record it, otherwise WebM.
- Media stays in the browser and is not stored in the project file.
