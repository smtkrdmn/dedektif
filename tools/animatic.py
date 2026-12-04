"""Rough moving draft (animatic) from the three.js planner, before any Blender render.

Usage: python tools/animatic.py p1_open10 renders/tests/p1_open10_animatic.mp4
Opens planner/index.html in headless Chromium (planner/capture.mjs), grabs every
frame of the plan, then adds fades and captions with tools/post_frames.py.
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(shot, out):
    baked = os.path.join(tempfile.mkdtemp(), f"{shot}.frames.json")
    subprocess.run(["node", os.path.join(ROOT, "planner", "bake.mjs"),
                    os.path.join(ROOT, "planner", "shots", f"{shot}.json"), baked], check=True)
    fdir = tempfile.mkdtemp()
    subprocess.run(["node", os.path.join(ROOT, "planner", "capture.mjs"), shot, fdir], check=True)
    mix = os.path.join(ROOT, "renders", "audio", f"{shot}_mix.wav")
    extra = ["--audio", mix] if os.path.exists(mix) else []
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "post_frames.py"), baked, fdir, out] + extra, check=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
