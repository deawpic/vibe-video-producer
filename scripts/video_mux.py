# -*- coding: utf-8 -*-
"""Cross-Platform FFmpeg Splice, Sidechain-Duck Mix/Mux (-14 LUFS), and Media Probe.

Supports:
- Splice CCTV/insert clips into main video
- Sidechain-duck sound bed OR user-supplied BGM music (Suno/Udio/stock) under voiceover
  with automatic BGM looping & -14 LUFS EBU R128 mastering
- Iron Law ffprobe video verification
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.verifier import MediaOutputVerifier


def splice_video(main_mp4: str, insert_mp4: str, start_frame: int, end_frame: int, out_mp4: str) -> None:
    """Replace frames [start_frame, end_frame) of main_mp4 with insert_mp4."""
    Path(out_mp4).parent.mkdir(parents=True, exist_ok=True)
    filter_complex = (
        f"[0:v]trim=end_frame={start_frame},setpts=PTS-STARTPTS[a];"
        f"[0:v]trim=start_frame={end_frame},setpts=PTS-STARTPTS[c];"
        f"[a][1:v][c]concat=n=3:v=1[v]"
    )
    cmd = [
        "ffmpeg", "-loglevel", "error", "-y",
        "-i", main_mp4, "-i", insert_mp4,
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", out_mp4,
    ]
    subprocess.run(cmd, check=True)
    print(f"[OK] Spliced insert frames [{start_frame}, {end_frame}) -> {out_mp4}")


def mix_and_mux(
    video_mp4: str,
    voiceover_path: str,
    bed_wav: str,
    out_mp4: str,
    bgm_volume: float = 0.28,
    loop_bed: bool = False,
) -> None:
    """Sidechain-duck sound bed or user BGM under voiceover, normalize to -14 LUFS, export H.264/AAC MP4."""
    Path(out_mp4).parent.mkdir(parents=True, exist_ok=True)
    bed_input = (["-stream_loop", "-1", "-i", bed_wav] if loop_bed else ["-i", bed_wav])
    vol_filter = f",volume={bgm_volume}" if loop_bed else ""
    filter_complex = (
        "[1:a]aresample=48000,asplit=2[v1][v2];"
        f"[2:a]aresample=48000,aformat=channel_layouts=stereo{vol_filter}[b];"
        "[b][v1]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300[bd];"
        "[bd][v2]amix=inputs=2:duration=shortest:normalize=0,loudnorm=I=-14:TP=-1.5[a]"
    )
    cmd = [
        "ffmpeg", "-loglevel", "error", "-y",
        "-i", video_mp4,
        "-i", voiceover_path,
        *bed_input,
        "-filter_complex", filter_complex,
        "-map", "0:v", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        out_mp4,
    ]
    subprocess.run(cmd, check=True)
    print(f"[OK] Mastered final 1080p (-14 LUFS) video -> {out_mp4}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Cross-Platform FFmpeg Splice, Mux (-14 LUFS) & Probe")
    sub = parser.add_subparsers(dest="command", required=True)

    p_splice = sub.add_parser("splice", help="Splice CCTV/insert video into main video")
    p_splice.add_argument("main_mp4")
    p_splice.add_argument("insert_mp4")
    p_splice.add_argument("start_frame", type=int)
    p_splice.add_argument("end_frame", type=int)
    p_splice.add_argument("out_mp4")

    p_mux = sub.add_parser("mux", help="Sidechain-duck sound bed or user BGM + -14 LUFS normalize + mux")
    p_mux.add_argument("video_mp4")
    p_mux.add_argument("voiceover")
    p_mux.add_argument("bed_wav", help="Path to synthesized sound_bed.wav or user BGM (.mp3/.wav)")
    p_mux.add_argument("out_mp4")
    p_mux.add_argument("--loop-bed", action="store_true", help="Loop user BGM music track to cover full video")
    p_mux.add_argument("--bgm-volume", type=float, default=0.28, help="Base volume for looped user BGM (default 0.28)")

    p_probe = sub.add_parser("probe", help="Verify rendered video using ffprobe Iron Law")
    p_probe.add_argument("video_mp4")
    p_probe.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])

    args = parser.parse_args()
    if args.command == "splice":
        splice_video(args.main_mp4, args.insert_mp4, args.start_frame, args.end_frame, args.out_mp4)
    elif args.command == "mux":
        mix_and_mux(
            args.video_mp4,
            args.voiceover,
            args.bed_wav,
            args.out_mp4,
            bgm_volume=args.bgm_volume,
            loop_bed=args.loop_bed,
        )
    elif args.command == "probe":
        report = MediaOutputVerifier.verify_video(args.video_mp4, expected_aspect=args.aspect)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if not report["passed"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
