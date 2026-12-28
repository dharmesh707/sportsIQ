"""Rule-based badminton biomechanics analysis for a local video file."""

import math
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np


MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "pose_landmarker_full.task"
_VALID_HANDS = ("right", "left")
_LANDMARKS = {
    "left_shoulder": 11,
    "right_shoulder": 12,
    "left_elbow": 13,
    "right_elbow": 14,
    "left_wrist": 15,
    "right_wrist": 16,
    "left_hip": 23,
    "right_hip": 24,
    "left_knee": 25,
    "right_knee": 26,
    "left_ankle": 27,
    "right_ankle": 28,
}
_TEMPLATES = {
    "viktor_axelsen": {
        "elbow_angle": 165,
        "shoulder_elevation": 25,
        "knee_angle": 160,
        "torso_inclination": 12,
    },
    "kento_momota": {
        "elbow_angle": 160,
        "shoulder_elevation": 20,
        "knee_angle": 155,
        "torso_inclination": 10,
    },
}


def _validate_dominant_hand(dominant_hand: str) -> str:
    if dominant_hand not in _VALID_HANDS:
        raise ValueError(f"Invalid dominant_hand: {dominant_hand!r}. Expected 'right' or 'left'.")
    return dominant_hand


def _validate_frame_size(frame_width: int, frame_height: int) -> None:
    if frame_width <= 0 or frame_height <= 0:
        raise ValueError(
            f"Frame dimensions must be positive, got width={frame_width}, height={frame_height}."
        )


def _angle(first: np.ndarray, vertex: np.ndarray, last: np.ndarray) -> float:
    first_vector = first - vertex
    last_vector = last - vertex
    denominator = np.linalg.norm(first_vector) * np.linalg.norm(last_vector)
    if denominator == 0:
        return 0.0
    return math.degrees(math.acos(float(np.clip(np.dot(first_vector, last_vector) / denominator, -1, 1))))


def _point_px(landmarks, name: str, frame_width: int, frame_height: int) -> np.ndarray:
    landmark = landmarks[_LANDMARKS[name]]
    return np.array([landmark.x * frame_width, landmark.y * frame_height], dtype=float)


def _frame_angles(
    landmarks,
    frame_width: int,
    frame_height: int,
    dominant_hand: str = "right",
) -> dict[str, float]:
    _validate_frame_size(frame_width, frame_height)
    side = _validate_dominant_hand(dominant_hand)

    shoulder = _point_px(landmarks, f"{side}_shoulder", frame_width, frame_height)
    elbow = _point_px(landmarks, f"{side}_elbow", frame_width, frame_height)
    wrist = _point_px(landmarks, f"{side}_wrist", frame_width, frame_height)
    hip = _point_px(landmarks, f"{side}_hip", frame_width, frame_height)
    knee = _point_px(landmarks, f"{side}_knee", frame_width, frame_height)
    ankle = _point_px(landmarks, f"{side}_ankle", frame_width, frame_height)

    # Image +y points downward, so subtract shoulder.y from hip.y / wrist.y to make "up" positive.
    torso_dx = shoulder[0] - hip[0]
    torso_dy_up = hip[1] - shoulder[1]
    torso_inclination = (
        0.0
        if torso_dx == 0 and torso_dy_up == 0
        else abs(math.degrees(math.atan2(torso_dx, torso_dy_up)))
    )

    arm_dx = wrist[0] - shoulder[0]
    arm_dy_up = shoulder[1] - wrist[1]
    shoulder_elevation = (
        0.0
        if arm_dx == 0 and arm_dy_up == 0
        else math.degrees(math.atan2(arm_dy_up, abs(arm_dx)))
    )

    return {
        "elbow_angle": _angle(shoulder, elbow, wrist),
        "shoulder_elevation": shoulder_elevation,
        "knee_angle": _angle(hip, knee, ankle),
        "torso_inclination": torso_inclination,
    }


def analyze(
    video_path: str | Path,
    template_name: str = "viktor_axelsen",
    dominant_hand: str = "right",
) -> dict:
    """Analyze a video and return JSON-serializable detector output."""
    if template_name not in _TEMPLATES:
        raise ValueError(f"Unknown template: {template_name}")
    side = _validate_dominant_hand(dominant_hand)
    if not MODEL_PATH.exists():
        raise FileNotFoundError("MediaPipe model not found: models/pose_landmarker_full.task")

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise ValueError(f"Could not open video: {video_path}")
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    frame_count = 0
    poses = []
    wrist_y = []
    wrist_landmark_index = _LANDMARKS[f"{side}_wrist"]
    try:
        base_options = mp.tasks.BaseOptions(model_asset_path=str(MODEL_PATH))
        options = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=base_options,
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_poses=1,
        )
        with mp.tasks.vision.PoseLandmarker.create_from_options(options) as landmarker:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                frame_height, frame_width = frame.shape[:2]
                timestamp_ms = int(frame_count * 1000 / fps) if fps else frame_count
                image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                detection = landmarker.detect_for_video(image, timestamp_ms)
                frame_count += 1
                if detection.pose_landmarks:
                    landmarks = detection.pose_landmarks[0]
                    poses.append((frame_count - 1, landmarks, frame_width, frame_height))
                    wrist_y.append(float(landmarks[wrist_landmark_index].y))
    finally:
        capture.release()

    detection_rate = len(poses) / frame_count if frame_count else 0.0
    if len(poses) < 5 or detection_rate < 0.3:
        raise ValueError(
            f"Insufficient pose detection: {len(poses)} detected frames out of {frame_count} "
            f"({detection_rate:.1%})"
        )

    velocity = np.abs(np.diff(wrist_y))
    contact_index = int(np.argmax(velocity) + 1) if len(velocity) else 0
    contact_frame, contact_landmarks, contact_width, contact_height = poses[contact_index]
    angles = {
        key: round(value, 1)
        for key, value in _frame_angles(
            contact_landmarks,
            contact_width,
            contact_height,
            dominant_hand=side,
        ).items()
    }
    template = _TEMPLATES[template_name]
    differences = [abs(angles[key] - value) for key, value in template.items()]
    template_similarity = max(0.0, 100.0 - sum(differences) / len(differences) * 2.0)
    technique_score = max(0.0, min(100.0, template_similarity))
    wrist_peak = float(velocity.max()) if len(velocity) else 0.0
    if wrist_peak > 0.08 and angles["knee_angle"] < 150:
        shot_type = "JUMP_SMASH"
    elif wrist_peak > 0.08:
        shot_type = "STICK_SMASH"
    elif angles["shoulder_elevation"] > 45:
        shot_type = "FH_CLEAR"
    elif angles["elbow_angle"] < 120:
        shot_type = "FH_DROP"
    else:
        shot_type = "FH_DRIVE"
    return {
        "video": str(video_path), "fps": fps, "detected_frames": len(poses),
        "detection_rate": round(detection_rate, 4), "contact_frame": contact_frame,
        "shot_type": shot_type, "angles": angles, "technique_score": round(technique_score, 1),
        "template": template_name, "template_similarity": round(template_similarity, 1),
    }