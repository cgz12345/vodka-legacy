"""Sample decoded luma in fixed screen rectangles, without inventing frames.

The camera must be stationary or registered. This is a localization measure,
not an automatic quality judgment or a native/FG frame classifier.
"""
import argparse
import csv
import hashlib
import json
import subprocess
import sys

import numpy as np


def parse_roi(s):
    name, *coordinates = s.split(":")
    if not name or len(coordinates) != 4:
        raise ValueError("ROI syntax is name:x:y:width:height")
    return (name, *map(int, coordinates))


def measure(frame, roi, threshold):
    _, x, y, w, h = roi
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > frame.shape[1] or y + h > frame.shape[0]:
        raise ValueError(f"ROI outside decoded frame: {roi}")
    values = frame[y:y+h, x:x+w]
    return float(values.mean()), float((values < threshold).mean())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video")
    p.add_argument("--roi", action="append", required=True, type=parse_roi)
    p.add_argument("--threshold", type=int, default=80)
    args = p.parse_args()
    if not 0 <= args.threshold <= 255 or len(set(r[0] for r in args.roi)) != len(args.roi):
        p.error("threshold must be 0..255 and ROI names unique")
    meta = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams",
        "-show_frames", "-show_entries", "stream=width,height:frame=best_effort_timestamp_time",
        "-of", "json", args.video]))
    stream, = meta["streams"]
    w, h = stream["width"], stream["height"]
    timestamps = [f["best_effort_timestamp_time"] for f in meta["frames"]]
    with open(args.video, "rb") as src:
        digest = hashlib.file_digest(src, "sha256").hexdigest()
    print(f"sha256={digest} dimensions={w}x{h} decoded_timestamps={len(timestamps)}", file=sys.stderr)
    writer = csv.writer(sys.stdout)
    writer.writerow(["frame", "pts_seconds", "roi", "mean_luma", "dark_fraction"])
    with subprocess.Popen(["ffmpeg", "-v", "error", "-i", args.video, "-map", "0:v:0",
                           "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                          stdout=subprocess.PIPE) as proc:
        try:
            for i, t in enumerate(timestamps):
                data = proc.stdout.read(w*h)
                if len(data) != w*h:
                    raise ValueError(f"truncated decoded frame {i}")
                frame = np.frombuffer(data, dtype=np.uint8).reshape(h, w)
                for roi in args.roi:
                    mean, fraction = measure(frame, roi, args.threshold)
                    writer.writerow([i, t, roi[0], f"{mean:.4f}", f"{fraction:.6f}"])
            if proc.stdout.read(1):
                raise ValueError("more decoded frames than timestamp records")
            if proc.wait() != 0:
                raise ValueError("ffmpeg failed")
        finally:
            if proc.poll() is None:
                proc.kill()


if __name__ == "__main__":
    main()
