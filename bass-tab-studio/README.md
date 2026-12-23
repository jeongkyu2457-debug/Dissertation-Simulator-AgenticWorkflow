# Bass Tab Studio

A single-file web app that makes vertical bass practice videos: performance clip on top, scrolling tab in the middle, glowing fretboard and practice tips below. Open `index.html` in a current Chrome, Edge or Safari; there is no build step.

## Use

1. Load a video or audio file (optional; without one, the built-in bass sound plays the tab).
2. Set BPM and the time of the first beat, or tap the tempo.
3. Write the tab as text, click the fretboard to enter notes, or generate a draft from the audio and correct it.
4. Practise with slow-down, A-B loop and metronome, then export the video.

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
