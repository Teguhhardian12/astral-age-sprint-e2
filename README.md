# Astral Age Sprint — Entry 2

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/Teguhhardian12/astral-age-sprint-e2/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/Teguhhardian12/astral-age-sprint-e2/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 45-second vertical pilot for an 80s New Age space-magic fantasy series,
made for the [Astral Age Sprint bounty](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
on make.fun.

## The video

A hooded traveller crosses eight linked shots of star magic: a synthwave sun
rises behind them, they walk a chrome platform under floating octahedra, a
giant glowing sigil turns in the sky, a chrome obelisk crowns a nebula canyon,
the sun sinks over a grid sea, a crystal rune forest hums, a portal eclipse
bursts open — and the traveller returns, large as the opening, orb in hand,
under a dawn nebula.

Everything is original and procedural: every frame is drawn from scratch with
numpy + PIL (`generate.py`), and the synth-pad score is synthesized from
scratch with numpy (`audio.py`). No borrowed footage, art, music, or characters.

## Files

- `video.mp4` — 45 s, 720x1280 vertical, H.264 + AAC
- `keyframes.jpg` — the 8-still sheet, made from `video.mp4` with the exact
  ffmpeg/ffprobe commands from the bounty rules
- `generate.py` — renders all 1080 frames and encodes the video
- `audio.py` — synthesizes the original 45 s synth-pad score to `audio.wav`
- `main.py` — the make.fun entry point (stdlib only): copies `keyframes.jpg`
  to `$MAKEFUN_OUTPUT_DIR/entry.png` and prints that path

## Reproduce

```sh
python3 audio.py            # writes audio.wav (45 s, stereo)
python3 generate.py video.mp4 audio.wav
```

`generate.py` renders 1080 frames at 24 fps and pipes them to ffmpeg.
