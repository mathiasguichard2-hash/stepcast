# stepcast

Turn a lesson script and a voiceover into a synced, step-by-step explainer video, drawn entirely with code.

stepcast renders a 1920×1080 whiteboard video: a title card, the problem and the rule on the left, then each step appears on the right as the narrator reaches it, the result is highlighted, and an end card closes the video. Math is typeset with matplotlib's mathtext, so you write expressions in LaTeX syntax. No AI video generator is involved; every frame is drawn with Pillow and encoded with ffmpeg.

It was built to produce a 9-video algebra tutorial series ("Mate sin Miedo") for a university math course.

## What it does

- **Lesson file in, video out.** A lesson is one JSON file: the problem, the rule, the steps, the result, an optional check/tip box, and the narration script split into sections.
- **Syncs to your voice.** Pass a narration file (your own recording or a TTS export) and stepcast finds where each section starts by looking at the pauses in the audio, then shows each step on screen when it is said.
- **Holds steps on screen.** `--min-seconds` stretches the video by keeping each step visible a little longer after it is spoken (useful when a video has a minimum length), with a soft background pad under the pauses.
- **Any language.** Board labels, end card text and brand name are all set in the lesson file. The examples include English and Spanish.

## Install

Requires Python 3.10+ and [ffmpeg](https://ffmpeg.org/) on your PATH.

```bash
git clone https://github.com/mathiasguichard2-hash/stepcast
cd stepcast
pip install -r requirements.txt
```

## Usage

Silent video, timed from the script length:

```bash
python -m stepcast examples/order_of_operations.json -o lesson.mp4
```

Synced to a narration file, at least 2 minutes long:

```bash
python -m stepcast examples/producto_notable_es.json -v narration.mp3 --min-seconds 120 -o lesson.mp4
```

The command prints where each section starts, which you can paste into a YouTube description as chapters.

## Lesson format

```json
{
  "brand": {"name": "Math", "accent_name": "Without Fear", "icon": "x^2", "tagline": "Step by step, no rush"},
  "label": "Lesson 1",
  "title": "Order of operations with real numbers",
  "short": "Order of operations",
  "problem": "12-3\\cdot(4-6)+8\\div 2",
  "rules": ["Order of operations:", "1. Parentheses", "$(a+b)^2=a^2+2ab+b^2$"],
  "steps": [
    {"label": "Solve the parentheses", "lines": ["4-6=-2", "12-3\\cdot(-2)+8\\div 2"]},
    {"label": "Try both pairs", "lines": [{"tex": "2+6=8", "mark": "no"}, {"tex": "3+4=7", "mark": "ok"}]}
  ],
  "result": "22",
  "result_note": "Common mistake: adding before multiplying.",
  "extra": {"kind": "check", "label": "Check", "lines": [{"tex": "x=1:\\ 10=10", "mark": "ok"}]},
  "next": "Multiplying polynomials",
  "script": [
    {"section": "title", "text": "Hi! Today we solve..."},
    {"section": "context", "text": "The secret is the order..."},
    {"section": "step 1", "text": "Step one..."},
    {"section": "result", "text": "The result is twenty-two."},
    {"section": "end", "text": "See you next time!"}
  ]
}
```

- `rules` lines that start with `$` are rendered as math; the rest as text.
- Step lines are math. Add `"mark": "ok"` or `"no"` to draw a check or a cross next to a line.
- `extra.kind` is `check`, `error` or `tip`.
- `script` sections: `title`, `context`, `step N`, `result`, `extra`, `end`. Write the narration exactly as it will be spoken, one section per entry, so the sync can match it to the audio.
- Optional `board_labels` and `end_text` translate the on-screen words (see `examples/producto_notable_es.json`).

## How the sync works

ffmpeg's `silencedetect` lists the pauses in the narration. stepcast assumes speech time is roughly proportional to the number of characters, estimates where each section starts, and snaps each estimate to the nearest pause, preferring longer ones. Each section's audio is then placed on the timeline where that section appears, with optional holds in between.

It works best when the narration pauses briefly between sections, which TTS tools do at paragraph breaks.

## Limitations

- One layout (whiteboard, 16:9). Vertical video is not supported yet.
- Sync is pause-based, not speech recognition: a very long section with no pauses near its start can land a beat early or late.
- Fonts: Poppins is bundled (SIL Open Font License, see `stepcast/fonts/OFL.txt`); math uses matplotlib's DejaVu Sans.

## License

MIT
