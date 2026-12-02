import argparse
from .render import render

def main():
    p = argparse.ArgumentParser(prog="stepcast", description="Render a step-by-step explainer video from a lesson file.")
    p.add_argument("lesson", help="lesson .json file")
    p.add_argument("-o", "--out", default="out.mp4", help="output video (default: out.mp4)")
    p.add_argument("-v", "--voice", help="narration audio (mp3/wav); sections are synced to its pauses")
    p.add_argument("--min-seconds", type=float, default=0.0, help="stretch the video with on-screen holds to at least this length")
    a = p.parse_args()
    segs, total = render(a.lesson, a.out, a.voice, a.min_seconds)
    print(f"wrote {a.out} ({total:.1f}s)")
    for stage, t in segs:
        print(f"  {int(t // 60)}:{int(t % 60):02d}  {stage}")

if __name__ == "__main__":
    main()
