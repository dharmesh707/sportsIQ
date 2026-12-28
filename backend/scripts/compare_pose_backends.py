"""Compare RTMPose and MediaPipe on a folder of video clips.

Saves per-backend overlay videos, contact-frame PNG snapshots for visual
inspection, and a summary JSON report with detection rate, wrist confidence
near contact, and seconds per clip.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

import cv2

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analyze_badminton_video_rule_based import (  # noqa: E402
    DEFAULT_MIN_JOINT_CONFIDENCE,
    JointPoint,
    PoseDetectionResult,
    _check_contact_confidence,
    _frame_angles,
    _get_rtmpose_body,
    _validate_dominant_hand,
    detect_contact_index,
    detect_video_poses,
    resolve_pose_backend,
)

VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm", ".mkv"}

_SKELETON_EDGES = (
    ("left_shoulder", "right_shoulder"),
    ("left_shoulder", "left_elbow"),
    ("left_elbow", "left_wrist"),
    ("right_shoulder", "right_elbow"),
    ("right_elbow", "right_wrist"),
    ("left_shoulder", "left_hip"),
    ("right_shoulder", "right_hip"),
    ("left_hip", "right_hip"),
    ("left_hip", "left_knee"),
    ("left_knee", "left_ankle"),
    ("right_hip", "right_knee"),
    ("right_knee", "right_ankle"),
)


def _list_clips(input_dir: Path | None, video: Path | None) -> list[Path]:
    if video is not None:
        if not video.exists():
            raise FileNotFoundError(f"Video not found: {video}")
        return [video]
    if input_dir is None:
        raise ValueError("Provide either --input-dir or --video.")
    if not input_dir.is_dir():
        raise NotADirectoryError(f"Not a directory: {input_dir}")
    clips = sorted(
        path for path in input_dir.iterdir()
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
    )
    if not clips:
        raise ValueError(f"No video clips found in {input_dir}")
    return clips


def _draw_overlay(
    frame,
    joints: dict[str, JointPoint] | None,
    *,
    backend: str,
    frame_index: int,
    dominant_hand: str,
    kpt_thr: float,
    is_contact: bool,
):
    canvas = frame.copy()
    wrist_name = f"{dominant_hand}_wrist"
    wrist_conf_text = "n/a"

    if joints is not None:
        wrist_conf_text = f"{joints[wrist_name].confidence:.2f}"
        for start_name, end_name in _SKELETON_EDGES:
            start = joints[start_name]
            end = joints[end_name]
            if start.confidence >= kpt_thr and end.confidence >= kpt_thr:
                color = (0, 220, 0)
            else:
                color = (0, 80, 255)
            cv2.line(
                canvas,
                (int(round(start.x)), int(round(start.y))),
                (int(round(end.x)), int(round(end.y))),
                color,
                2,
            )

        for name, pt in joints.items():
            color = (0, 255, 0) if pt.confidence >= kpt_thr else (0, 0, 255)
            radius = 6 if name == wrist_name else 4
            cv2.circle(canvas, (int(round(pt.x)), int(round(pt.y))), radius, color, -1)

    label = f"{backend} | frame {frame_index} | {wrist_name} conf={wrist_conf_text}"
    if is_contact:
        label += " | CONTACT"
    cv2.putText(canvas, label, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(canvas, label, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    return canvas


def _write_outputs(
    video_path: Path,
    detection: PoseDetectionResult,
    clip_output_dir: Path,
    *,
    dominant_hand: str,
    contact_frame: int | None,
    kpt_thr: float,
) -> tuple[Path, Path | None]:
    clip_output_dir.mkdir(parents=True, exist_ok=True)
    overlay_path = clip_output_dir / f"{detection.backend}_overlay.mp4"
    contact_image_path: Path | None = None

    pose_by_frame = {frame_idx: joints for frame_idx, joints, _w, _h in detection.poses}
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise ValueError(f"Could not open video for overlay: {video_path}")
    fps = detection.fps if detection.fps > 0 else 30.0
    writer: cv2.VideoWriter | None = None
    frame_index = 0
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            if writer is None:
                height, width = frame.shape[:2]
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                writer = cv2.VideoWriter(str(overlay_path), fourcc, fps, (width, height))
            is_contact = contact_frame is not None and frame_index == contact_frame
            annotated = _draw_overlay(
                frame,
                pose_by_frame.get(frame_index),
                backend=detection.backend,
                frame_index=frame_index,
                dominant_hand=dominant_hand,
                kpt_thr=kpt_thr,
                is_contact=is_contact,
            )
            writer.write(annotated)
            if is_contact:
                contact_image_path = clip_output_dir / f"{detection.backend}_contact_frame_{frame_index}.png"
                cv2.imwrite(str(contact_image_path), annotated)
            frame_index += 1
    finally:
        capture.release()
        if writer is not None:
            writer.release()

    return overlay_path, contact_image_path


def _wrist_confidence_stats(
    poses: list[tuple[int, dict[str, JointPoint], int, int]],
    contact_frame: int,
    dominant_hand: str,
    contact_window: int,
) -> tuple[float, float]:
    wrist_name = f"{dominant_hand}_wrist"
    at_contact = 0.0
    near_values: list[float] = []
    for frame_idx, joints, _w, _h in poses:
        conf = joints[wrist_name].confidence
        if frame_idx == contact_frame:
            at_contact = conf
        if abs(frame_idx - contact_frame) <= contact_window:
            near_values.append(conf)
    mean_near = sum(near_values) / len(near_values) if near_values else 0.0
    return at_contact, mean_near


def compare_clip_backend(
    video_path: Path,
    backend: str,
    output_dir: Path,
    *,
    dominant_hand: str = "right",
    contact_window: int = 2,
    kpt_thr: float = DEFAULT_MIN_JOINT_CONFIDENCE,
    rtmpose_body: Any | None = None,
) -> dict[str, Any]:
    """Run one backend on one clip, save overlay + contact PNG, and return metrics."""
    resolved = resolve_pose_backend(backend)
    side = _validate_dominant_hand(dominant_hand)
    clip_output_dir = output_dir / video_path.stem

    detection = detect_video_poses(video_path, pose_backend=resolved, rtmpose_body=rtmpose_body)
    contact_frame: int | None = None
    wrist_conf_at_contact: float | None = None
    mean_wrist_conf_near: float | None = None
    angles: dict[str, float] | None = None
    contact_error: str | None = None

    if detection.poses:
        contact_index, _wrist_peak = detect_contact_index(detection.poses, dominant_hand=side)
        contact_frame, contact_joints, contact_w, contact_h = detection.poses[contact_index]
        wrist_conf_at_contact, mean_wrist_conf_near = _wrist_confidence_stats(
            detection.poses,
            contact_frame=contact_frame,
            dominant_hand=side,
            contact_window=contact_window,
        )
        try:
            _check_contact_confidence(
                contact_joints,
                contact_frame=contact_frame,
                dominant_hand=side,
                min_joint_confidence=kpt_thr,
            )
            angles = {
                key: round(val, 1)
                for key, val in _frame_angles(contact_joints, contact_w, contact_h, side).items()
            }
        except ValueError as exc:
            contact_error = str(exc)

    overlay_path, contact_image_path = _write_outputs(
        video_path,
        detection,
        clip_output_dir,
        dominant_hand=side,
        contact_frame=contact_frame,
        kpt_thr=kpt_thr,
    )

    return {
        "clip": video_path.name,
        "video": str(video_path),
        "backend": resolved,
        "frames": detection.frame_count,
        "detected_frames": len(detection.poses),
        "detection_rate": round(detection.detection_rate, 4),
        "contact_frame": contact_frame,
        "wrist_confidence_at_contact": (
            None if wrist_conf_at_contact is None else round(wrist_conf_at_contact, 4)
        ),
        "mean_wrist_confidence_near_contact": (
            None if mean_wrist_conf_near is None else round(mean_wrist_conf_near, 4)
        ),
        "seconds_per_clip": round(detection.elapsed_seconds, 3),
        "init_seconds": round(detection.init_seconds, 3),
        "angles": angles,
        "contact_error": contact_error,
        "overlay_video": str(overlay_path),
        "contact_frame_image": None if contact_image_path is None else str(contact_image_path),
    }


def run_comparison(
    clips: list[Path],
    output_dir: Path,
    backends: list[str],
    *,
    dominant_hand: str = "right",
    contact_window: int = 2,
    kpt_thr: float = DEFAULT_MIN_JOINT_CONFIDENCE,
) -> list[dict[str, Any]]:
    """Run all requested backends across all clips and write summary.json."""
    output_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    rtmpose_body: Any | None = None

    for backend in backends:
        resolved = resolve_pose_backend(backend)
        if resolved == "rtmpose" and rtmpose_body is None:
            try:
                rtmpose_body = _get_rtmpose_body()
            except Exception as exc:
                for clip in clips:
                    results.append({
                        "clip": clip.name,
                        "video": str(clip),
                        "backend": resolved,
                        "error": f"Backend init failed: {exc}",
                    })
                continue

        for clip in clips:
            try:
                entry = compare_clip_backend(
                    clip,
                    resolved,
                    output_dir,
                    dominant_hand=dominant_hand,
                    contact_window=contact_window,
                    kpt_thr=kpt_thr,
                    rtmpose_body=rtmpose_body if resolved == "rtmpose" else None,
                )
            except Exception as exc:
                entry = {
                    "clip": clip.name,
                    "video": str(clip),
                    "backend": resolved,
                    "error": str(exc),
                }
            results.append(entry)

    summary_path = output_dir / "summary.json"
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def _print_summary(results: list[dict[str, Any]]) -> None:
    header = (
        f"{'clip':<32} {'backend':<10} {'det_rate':>8} {'contact':>7} "
        f"{'wrist@c':>8} {'wrist±w':>8} {'sec':>7}  status"
    )
    print(header)
    print("-" * len(header))
    for row in results:
        if "error" in row:
            print(f"{row['clip']:<32} {row['backend']:<10} {'-':>8} {'-':>7} {'-':>8} {'-':>8} {'-':>7}  ERROR: {row['error']}")
            continue
        det_rate = f"{row['detection_rate']:.3f}"
        contact = "-" if row["contact_frame"] is None else str(row["contact_frame"])
        wc = "-" if row["wrist_confidence_at_contact"] is None else f"{row['wrist_confidence_at_contact']:.3f}"
        wn = "-" if row["mean_wrist_confidence_near_contact"] is None else f"{row['mean_wrist_confidence_near_contact']:.3f}"
        sec = f"{row['seconds_per_clip']:.2f}"
        status = row["contact_error"] or "ok"
        print(f"{row['clip']:<32} {row['backend']:<10} {det_rate:>8} {contact:>7} {wc:>8} {wn:>8} {sec:>7}  {status}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare RTMPose and MediaPipe on badminton clips.")
    parser.add_argument("--input-dir", type=Path, default=None, help="Folder of video clips.")
    parser.add_argument("--video", type=Path, default=None, help="Single video clip to compare.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/benchmark/pose_compare"),
        help="Where overlay videos, contact PNGs, and summary.json are saved.",
    )
    parser.add_argument("--dominant-hand", choices=("right", "left"), default="right")
    parser.add_argument("--backends", default="rtmpose,mediapipe")
    parser.add_argument("--contact-window", type=int, default=2)
    parser.add_argument("--kpt-thr", type=float, default=DEFAULT_MIN_JOINT_CONFIDENCE)
    args = parser.parse_args()

    clips = _list_clips(args.input_dir, args.video)
    backends = [item.strip() for item in args.backends.split(",") if item.strip()]
    results = run_comparison(
        clips,
        args.output_dir,
        backends,
        dominant_hand=args.dominant_hand,
        contact_window=args.contact_window,
        kpt_thr=args.kpt_thr,
    )
    _print_summary(results)
    print(f"\nSaved summary to {args.output_dir / 'summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
