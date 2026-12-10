#!/usr/bin/env python3
"""Entry point for the make.fun grader (standard library only).

Copies the keyframes sheet (keyframes.jpg, built from video.mp4 with the
exact ffmpeg commands from the bounty rules) to $MAKEFUN_OUTPUT_DIR/entry.png
and prints that path.
"""
import os
import shutil

out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
shutil.copyfile(src, out)
os.chmod(out, 0o644)
print(out)
