"""Align a narration file to the sections of a script, using pauses in the audio."""
import re, subprocess

def detect_pauses(audio_path, noise_db=-35, min_dur=0.18):
    """Return [(start, end)] of silent stretches, using ffmpeg's silencedetect."""
    out = subprocess.run(["ffmpeg", "-i", audio_path, "-af", f"silencedetect=noise={noise_db}dB:d={min_dur}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", out)]
    return list(zip(starts, ends))

def duration(audio_path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio_path],
                         capture_output=True, text=True).stdout
    return float(out.strip())

def align_sections(audio_path, texts, start=0.0, end=None, window=2.5, long_pause_bonus=1.2):
    """Estimate where each section starts in the audio.

    Speech time is assumed to be proportional to the number of characters. Each
    estimated boundary is snapped to the nearest pause, preferring longer pauses.
    Returns a list of boundary times (len(texts) + 1), first = start, last = end.
    """
    end = end if end is not None else duration(audio_path)
    pauses = [p for p in detect_pauses(audio_path) if start + 0.3 < (p[0] + p[1]) / 2 < end - 0.3]
    speech = (end - start) - sum(b - a for a, b in pauses)

    def real(st):
        acc, prev = 0.0, start
        for a, b in pauses:
            if acc + (a - prev) >= st:
                return prev + (st - acc)
            acc += a - prev; prev = b
        return prev + (st - acc)

    total = sum(len(t) for t in texts)
    bounds, c = [start], 0
    for i, t in enumerate(texts):
        if i > 0:
            est = real(c / total * speech)
            cands = [(abs((a + b) / 2 - est) - long_pause_bonus * (b - a), (a + b) / 2) for a, b in pauses if abs((a + b) / 2 - est) < window]
            bounds.append(min(cands)[1] if cands else est)
        c += len(t)
    bounds.append(end)
    return bounds
