"""Build the timeline for a lesson and render it to an .mp4 (optionally with narration)."""
import json, os, subprocess, tempfile, wave
import numpy as np
from PIL import Image
from . import draw
from .sync import align_sections, duration

FPS = 30
SR = 44100

def stage_of(section):
    s = section.strip().lower()
    if s == "title": return "title"
    if s == "end": return "end"
    if s in ("context", "problem"): return 0
    if s.startswith("step"): return int(s.split()[1])
    if s == "result": return "result"
    return "extra"

def build_timeline(L, voice=None, min_total=0.0, lead=1.5, outro=4.0, wps=2.3):
    """Return (segments, total, audio_plan). segment = [stage, start, dur]."""
    texts = [s["text"] for s in L["script"]]
    stages = [stage_of(s["section"]) for s in L["script"]]
    if voice:
        b = align_sections(voice, texts)
        lens = [b[i + 1] - b[i] for i in range(len(texts))]
    else:
        b = None
        lens = [len(t.split()) / wps + 0.8 for t in texts]
    # extra holds so steps stay on screen long enough (and the video reaches min_total)
    weights = [1.5 if isinstance(s, int) and s > 0 else (1.0 if s in (0, "result", "extra") else 0.0) for s in stages]
    need = max(0.0, min_total - (sum(lens) + lead + outro))
    holds = [need * w / sum(weights) if sum(weights) else 0 for w in weights]
    segs, t, plan = [], 0.0, []
    for i, st in enumerate(stages):
        d = lens[i] + holds[i] + (lead if i == 0 else 0)
        segs.append([st, t, d]); t += d
        if b: plan.append((b[i], b[i + 1], holds[i]))
    if stages[-1] != "end":
        segs.append(["end", t, 5.0]); t += 5.0
    segs[-1][2] += outro; t += outro
    return segs, t, (lead, plan, outro)

def frame(L, lay, stage, lt, t, total):
    img = Image.new("RGB", (draw.W, draw.H), draw.THEME["bg"])
    if stage == "title": draw.title_card(img, lt, L)
    elif stage == "end": draw.end_card(img, lt, L)
    else: draw.board(img, lt, L, stage, lay)
    draw.progress(img, t, total)
    return img

def _audio(voice, total, plan, music_level=0.06):
    import librosa
    lead, segs, outro = plan
    y, _ = librosa.load(voice, sr=SR, mono=True)
    parts = [np.zeros(int(lead * SR))]
    for a, b, hold in segs:
        parts += [y[int(a * SR):int(b * SR)], np.zeros(int(hold * SR))]
    v = np.concatenate(parts)
    v = np.pad(v, (0, max(0, int(total * SR) - len(v))))[:int(total * SR)]
    tt = np.arange(len(v)) / SR
    chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
    pad = np.zeros_like(v)
    for k in range(int(total / 4) + 1):
        m = (tt >= k * 4) & (tt < k * 4 + 5)
        x = tt[m] - k * 4
        env = np.minimum(1, x / 1.2) * np.clip((5 - x) / 1.0, 0, 1)
        for f in chords[k % 4]:
            pad[m] += env * np.sin(np.pi * f * tt[m])
    pad /= np.max(np.abs(pad)) + 1e-9
    pad *= np.clip(tt, 0, 1) * np.clip((total - tt) / 2, 0, 1)
    return v + music_level * pad

def render(lesson_path, out_path, voice=None, min_total=0.0):
    L = json.load(open(lesson_path, encoding="utf-8"))
    lay = draw.layout_steps(L)
    segs, total, plan = build_timeline(L, voice, min_total)
    tmpdir = tempfile.mkdtemp()
    silent = os.path.join(tmpdir, "video.mp4")
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{draw.W}x{draw.H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-tune", "stillimage", silent], stdin=subprocess.PIPE)
    for stage, t0, dur in segs:
        nfr = round((t0 + dur) * FPS) - round(t0 * FPS)
        last = None
        for f in range(nfr):
            lt = f / FPS
            if lt < 0.7 or last is None or f % 15 == 0 or stage == "end":
                last = frame(L, lay, stage, lt, t0 + lt, total).tobytes()
            pr.stdin.write(last)
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed while encoding video")
    if voice:
        mix = _audio(voice, total, plan)
        wav = os.path.join(tmpdir, "audio.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-shortest", out_path], check=True)
    else:
        os.replace(silent, out_path)
    return [(s[0], round(s[1], 2)) for s in segs], total
