#!/usr/bin/env python3
"""Retired Mira drawing renderer. Prior source remains in Git history and sealed outputs."""
from learning_video_policy import reject_scripted_video

def build(out):
    reject_scripted_video()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    build(parser.parse_args().output_dir)
