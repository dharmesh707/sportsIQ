"""Rule-based badminton biomechanics analysis for a local video file."""

from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import time
from typing import Any

import cv2
import numpy as np

try:
    import mediapipe as mp
except ImportError:
    mp = None


MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "pose_landmarker_full.task"
REFERENCE_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "reference" / "badminton_smash_demo_reference.json"
)
DEFAULT_TEMPLATE_NAME = "demo_reference"
DEFAULT_POSE_BACKEND = "rtmpose"
VALID_POSE_BACKENDS = ("rtmpose", "mediapipe")
DEFAULT_MIN_JOINT_CONFIDENCE = 0.3
_VALID_HANDS = ("right", "left")

REQUIRED_JOINT_NAMES = (
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
)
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
_COCO_LANDMARKS = {
    "left_shoulder": 5,
    "right_shoulder": 6,
    "left_elbow": 7,
    "right_elbow": 8,
    "left_wrist": 9,
    "right_wrist": 10,
    "left_hip": 11,
    "right_hip": 12,
    "left_knee": 13,
    "right_knee": 14,
    "left_ankle": 15,
    "right_ankle": 16,
}
_FAULT_ADVICE = {
    ("elbow_angle", "low"): (
        "LOW_ELBOW_EXTENSION",
        "Extend the hitting arm higher so the elbow approaches straight alignment at contact.",
    ),
    ("elbow_angle", "high"): (
        "HIGH_ELBOW_EXTENSION",
        "Avoid hyperextending the elbow at contact; keep a controlled snap through the shuttle.",
    ),
    ("shoulder_elevation", "low"): (
        "LOW_ARM_ELEVATION",
        "Contact the shuttle higher in front of your body by raising the hitting arm earlier.",
    ),
    ("shoulder_elevation", "high"): (
        "HIGH_ARM_ELEVATION",
        "Meet the shuttle slightly further in front so you hit downward instead of behind your head.",
    ),
    ("knee_angle", "low"): (
        "LOW_KNEE_EXTENSION",
        "Drive up through the legs toward contact instead of staying collapsed in the knee.",
    ),
    ("knee_angle", "high"): (
        "HIGH_KNEE_EXTENSION",
        "Maintain slight athletic knee readiness before and through impact.",
    ),
    ("torso_inclination", "low"): (
        "LOW_TORSO_LEAN",
        "Allow a slight controlled forward lean into the smash to transfer body weight.",
    ),
    ("torso_inclination", "high"): (
        "HIGH_TORSO_LEAN",
        "Keep your torso more balanced upright at contact to avoid falling off axis.",
    ),
}
_ANGLE_LABELS = {
    "elbow_angle": "Elbow angle",
    "shoulder_elevation": "Arm elevation",
    "knee_angle": "Knee angle",
    "torso_inclination": "Torso lean",
}


def load_demo_reference(path: Path = REFERENCE_PATH) -> dict[str, Any]:
    """Load the measured demonstration reference ranges from JSON."""
    if not path.exists():
        raise FileNotFoundError(f"Demonstration reference not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _load_templates() -> dict[str, dict[str, float]]:
    reference = load_demo_reference()
    return {
        DEFAULT_TEMPLATE_NAME: {
            angle_name: float(spec["center"])
            for angle_name, spec in reference["angles"].items()
        }
    }


_TEMPLATES = _load_templates()

_RTMPOSE_BODY: Any = None


@dataclass(frozen=True)
class JointPoint:
    """Single 2D joint observation in pixel coordinates with a confidence score."""

    x: float
    y: float
    confidence: float


@dataclass(frozen=True)
class PoseDetectionResult:
    """Per-video pose detection output shared across RTMPose and MediaPipe."""

    backend: str
    fps: float
    frame_count: int
    frame_width: int
    frame_height: int
    poses: list[tuple[int, dict[str, JointPoint], int, int]]
    detection_rate: float
    elapsed_seconds: float
    init_seconds: float = 0.0


def _validate_dominant_hand(dominant_hand: str) -> str:
    if dominant_hand not in _VALID_HANDS:
        raise ValueError(f"Invalid dominant_hand: {dominant_hand!r}. Expected 'right' or 'left'.")
    return dominant_hand


def _validate_frame_size(frame_width: int, frame_height: int) -> None:
    if frame_width <= 0 or frame_height <= 0:
        raise ValueError(
            f"Frame dimensions must be positive, got width={frame_width}, height={frame_height}."
        )


def resolve_pose_backend(pose_backend: str | None = None) -> str:
    """Resolve POSE_BACKEND from explicit arg or env var (default: rtmpose)."""
    raw = os.getenv("POSE_BACKEND", DEFAULT_POSE_BACKEND) if pose_backend is None else pose_backend
    backend = str(raw).strip().lower()
    if backend not in VALID_POSE_BACKENDS:
        raise ValueError(
            f"Invalid POSE_BACKEND: {raw!r}. Expected one of: {', '.join(VALID_POSE_BACKENDS)}."
        )
    return backend


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _mediapipe_confidence(landmark: Any) -> float:
    visibility = getattr(landmark, "visibility", None)
    if visibility is not None:
        return _safe_float(visibility, 0.0)
    presence = getattr(landmark, "presence", None)
    if presence is not None:
        return _safe_float(presence, 0.0)
    return 1.0


def extract_mediapipe_persons(
    pose_landmarks_list: Any,
    frame_width: int,
    frame_height: int,
) -> list[dict[str, JointPoint]]:
    """Convert MediaPipe normalized pose lists into named pixel JointPoint dicts."""
    _validate_frame_size(frame_width, frame_height)
    persons: list[dict[str, JointPoint]] = []
    if not pose_landmarks_list:
        return persons
    for landmarks in pose_landmarks_list:
        joints: dict[str, JointPoint] = {}
        for name, index in _LANDMARKS.items():
            landmark = landmarks[index]
            joints[name] = JointPoint(
                x=_safe_float(landmark.x) * frame_width,
                y=_safe_float(landmark.y) * frame_height,
                confidence=_mediapipe_confidence(landmark),
            )
        persons.append(joints)
    return persons


def extract_rtmpose_persons(keypoints: Any, scores: Any) -> list[dict[str, JointPoint]]:
    """Convert RTMPose COCO keypoints (N, 17, 2) and scores (N, 17) into named pixel dicts."""
    kpts = np.asarray(keypoints, dtype=float)
    scrs = np.asarray(scores, dtype=float)
    if kpts.size == 0 or scrs.size == 0:
        return []
    if kpts.ndim == 2:
        kpts = kpts[np.newaxis, ...]
    if scrs.ndim == 1:
        scrs = scrs[np.newaxis, ...]
    person_count = min(kpts.shape[0], scrs.shape[0])
    persons: list[dict[str, JointPoint]] = []
    for person_index in range(person_count):
        joints: dict[str, JointPoint] = {}
        for name, coco_index in _COCO_LANDMARKS.items():
            x, y = kpts[person_index, coco_index, :2]
            conf = scrs[person_index, coco_index]
            joints[name] = JointPoint(
                x=_safe_float(x),
                y=_safe_float(y),
                confidence=_safe_float(conf),
            )
        persons.append(joints)
    return persons


def _person_bbox(joints: dict[str, JointPoint]) -> tuple[float, float, float, float] | None:
    confident = [pt for pt in joints.values() if pt.confidence >= 0.2]
    points = confident if len(confident) >= 2 else list(joints.values())
    if not points:
        return None
    xs = [pt.x for pt in points]
    ys = [pt.y for pt in points]
    return (min(xs), min(ys), max(xs), max(ys))


def _bbox_area(bbox: tuple[float, float, float, float]) -> float:
    return max(0.0, bbox[2] - bbox[0]) * max(0.0, bbox[3] - bbox[1])


def _bbox_center(bbox: tuple[float, float, float, float]) -> tuple[float, float]:
    return ((bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0)


def _bbox_diagonal(bbox: tuple[float, float, float, float]) -> float:
    return math.hypot(bbox[2] - bbox[0], bbox[3] - bbox[1])


class PlayerTracker:
    """Tracks one player across frames: starts on largest bbox, then nearest center."""

    def __init__(self, distance_scale: float = 0.6, min_distance_fraction: float = 0.15):
        self._distance_scale = distance_scale
        self._min_distance_fraction = min_distance_fraction
        self._prev_center: tuple[float, float] | None = None
        self._prev_diagonal: float = 0.0

    def select(
        self,
        persons: list[dict[str, JointPoint]],
        frame_width: int,
        frame_height: int,
    ) -> dict[str, JointPoint] | None:
        if not persons:
            return None
        candidates: list[tuple[dict[str, JointPoint], tuple[float, float, float, float]]] = []
        for person in persons:
            bbox = _person_bbox(person)
            if bbox is not None:
                candidates.append((person, bbox))
        if not candidates:
            return None

        if self._prev_center is None:
            chosen_person, chosen_bbox = max(candidates, key=lambda item: _bbox_area(item[1]))
        else:
            max_jump = max(
                self._prev_diagonal * self._distance_scale,
                min(frame_width, frame_height) * self._min_distance_fraction,
            )
            px, py = self._prev_center
            best_item = None
            best_dist = float("inf")
            for item in candidates:
                cx, cy = _bbox_center(item[1])
                dist = math.hypot(cx - px, cy - py)
                if dist <= max_jump and dist < best_dist:
                    best_dist = dist
                    best_item = item
            if best_item is None:
                return None
            chosen_person, chosen_bbox = best_item

        self._prev_center = _bbox_center(chosen_bbox)
        self._prev_diagonal = _bbox_diagonal(chosen_bbox)
        return chosen_person


def _create_rtmpose_body() -> Any:
    from rtmlib import Body

    return Body(
        mode="lightweight",
        to_openpose=False,
        backend="onnxruntime",
        device="cpu",
    )


def _get_rtmpose_body() -> Any:
    global _RTMPOSE_BODY
    if _RTMPOSE_BODY is None:
        _RTMPOSE_BODY = _create_rtmpose_body()
    return _RTMPOSE_BODY


def _angle(first: np.ndarray, vertex: np.ndarray, last: np.ndarray) -> float:
    first_vector = first - vertex
    last_vector = last - vertex
    denominator = np.linalg.norm(first_vector) * np.linalg.norm(last_vector)
    if denominator == 0:
        return 0.0
    return math.degrees(math.acos(float(np.clip(np.dot(first_vector, last_vector) / denominator, -1, 1))))


def _extract_point_px(landmarks, name: str, frame_width: int, frame_height: int) -> np.ndarray:
    if isinstance(landmarks, dict):
        point = landmarks[name]
        return np.array([point.x, point.y], dtype=float)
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

    shoulder = _extract_point_px(landmarks, f"{side}_shoulder", frame_width, frame_height)
    elbow = _extract_point_px(landmarks, f"{side}_elbow", frame_width, frame_height)
    wrist = _extract_point_px(landmarks, f"{side}_wrist", frame_width, frame_height)
    hip = _extract_point_px(landmarks, f"{side}_hip", frame_width, frame_height)
    knee = _extract_point_px(landmarks, f"{side}_knee", frame_width, frame_height)
    ankle = _extract_point_px(landmarks, f"{side}_ankle", frame_width, frame_height)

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


def detect_contact_index(
    poses: list[tuple[int, dict[str, JointPoint], int, int]],
    dominant_hand: str = "right",
    min_wrist_confidence: float = DEFAULT_MIN_JOINT_CONFIDENCE,
) -> tuple[int, float]:
    """Return (index_in_poses, local_peak_wrist_speed) using normalized wrist coordinates.

    Prefers the highest confident dominant-wrist frame while overhead
    (wrist.y < shoulder.y), which avoids pre-swing preparation spikes and
    video wipe transitions. Falls back to peak vertical wrist speed when the
    wrist is never confidently observed above the shoulder.
    """
    side = _validate_dominant_hand(dominant_hand)
    wrist_name = f"{side}_wrist"
    shoulder_name = f"{side}_shoulder"
    wrist_y_norm = np.array(
        [
            float(joints[wrist_name].y) / frame_height
            for _frame_idx, joints, _frame_width, frame_height in poses
        ],
        dtype=float,
    )
    velocity = np.abs(np.diff(wrist_y_norm))

    overhead_candidates = [
        idx
        for idx, (_frame_idx, joints, _frame_width, _frame_height) in enumerate(poses)
        if joints[wrist_name].confidence >= min_wrist_confidence
        and joints[wrist_name].y < joints[shoulder_name].y
    ]
    if overhead_candidates:
        contact_index = min(overhead_candidates, key=lambda idx: wrist_y_norm[idx])
    elif len(velocity) > 0:
        contact_index = int(np.argmax(velocity) + 1)
    else:
        return 0, 0.0

    # Measure peak speed in a local window around contact so distant cuts/wipes don't skew shot_type.
    start = max(0, contact_index - 2)
    end = min(len(velocity), contact_index + 5)
    local_velocity = velocity[start:end] if end > start else velocity
    wrist_peak = float(local_velocity.max()) if len(local_velocity) else 0.0
    return contact_index, wrist_peak


def evaluate_faults(
    angles: dict[str, float],
    contact_frame: int,
    reference: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[str], list[str], float]:
    """Compare contact angles against reference [low, high] bounds.

    Returns (faults, strengths, recommendations, score).
    """
    label = reference.get("label", "demonstration reference")
    rep_count = reference.get("source", {}).get("independent_reps", 1)
    reference_source = f"{label} (N={rep_count}, heuristic tolerance)"

    faults: list[dict[str, Any]] = []
    strengths: list[str] = []
    recommendations: list[str] = []
    outside_penalties: list[float] = []

    for angle_name, spec in reference["angles"].items():
        value = float(angles[angle_name])
        low = float(spec["low"])
        high = float(spec["high"])
        pretty = _ANGLE_LABELS.get(angle_name, angle_name.replace("_", " ").capitalize())

        if value < low:
            direction = "low"
            delta = low - value
            relation = "below"
        elif value > high:
            direction = "high"
            delta = value - high
            relation = "above"
        else:
            outside_penalties.append(0.0)
            strengths.append(
                f"{pretty} at contact ({value:.1f}°) is within the {label} range ({low:.1f}°–{high:.1f}°)."
            )
            continue

        outside_penalties.append(delta)
        fault_code, advice = _FAULT_ADVICE[(angle_name, direction)]
        faults.append(
            {
                "fault_code": fault_code,
                "type": "soft",
                "description": (
                    f"{pretty} at contact was {value:.1f}° ({relation} {label} {low:.1f}°–{high:.1f}°)."
                ),
                "frame": contact_frame,
                "reference_source": reference_source,
            }
        )
        recommendations.append(advice)

    if not recommendations:
        recommendations.append(
            f"All measured angles fell within the {label} range; keep consistent overhead contact."
        )
    avg_outside = sum(outside_penalties) / len(outside_penalties) if outside_penalties else 0.0
    score = max(0.0, min(100.0, 100.0 - avg_outside * 2.0))
    return faults, strengths, recommendations, score


def _check_contact_confidence(
    joints: dict[str, JointPoint],
    contact_frame: int,
    dominant_hand: str,
    min_joint_confidence: float,
) -> None:
    required = [
        f"{dominant_hand}_shoulder",
        f"{dominant_hand}_elbow",
        f"{dominant_hand}_wrist",
        f"{dominant_hand}_hip",
        f"{dominant_hand}_knee",
        f"{dominant_hand}_ankle",
    ]
    low_conf = [
        f"{name}={joints[name].confidence:.2f}"
        for name in required
        if joints[name].confidence < min_joint_confidence
    ]
    if low_conf:
        raise ValueError(
            f"Insufficient pose detection: low joint confidence at contact frame {contact_frame} "
            f"(min {min_joint_confidence:.2f}): {', '.join(low_conf)}"
        )


def _detect_with_rtmpose(
    capture: cv2.VideoCapture,
    rtmpose_body: Any | None = None,
) -> tuple[int, int, int, list[tuple[int, dict[str, JointPoint], int, int]], float, float]:
    init_start = time.perf_counter()
    body = _get_rtmpose_body() if rtmpose_body is None else rtmpose_body
    init_seconds = time.perf_counter() - init_start

    tracker = PlayerTracker()
    frame_count = 0
    last_width = 0
    last_height = 0
    poses: list[tuple[int, dict[str, JointPoint], int, int]] = []
    infer_start = time.perf_counter()
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frame_height, frame_width = frame.shape[:2]
        last_width, last_height = frame_width, frame_height
        keypoints, scores = body(frame)
        persons = extract_rtmpose_persons(keypoints, scores)
        tracked = tracker.select(persons, frame_width, frame_height)
        if tracked is not None:
            poses.append((frame_count, tracked, frame_width, frame_height))
        frame_count += 1
    elapsed_seconds = time.perf_counter() - infer_start
    return frame_count, last_width, last_height, poses, elapsed_seconds, init_seconds


def _detect_with_mediapipe(
    capture: cv2.VideoCapture,
    fps: float,
) -> tuple[int, int, int, list[tuple[int, dict[str, JointPoint], int, int]], float, float]:
    if mp is None:
        raise RuntimeError("MediaPipe is not installed. Set POSE_BACKEND=rtmpose or install mediapipe.")
    if not MODEL_PATH.exists():
        raise FileNotFoundError("MediaPipe model not found: models/pose_landmarker_full.task")

    init_start = time.perf_counter()
    base_options = mp.tasks.BaseOptions(model_asset_path=str(MODEL_PATH))
    options = mp.tasks.vision.PoseLandmarkerOptions(
        base_options=base_options,
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_poses=4,
    )
    tracker = PlayerTracker()
    frame_count = 0
    last_width = 0
    last_height = 0
    poses: list[tuple[int, dict[str, JointPoint], int, int]] = []
    with mp.tasks.vision.PoseLandmarker.create_from_options(options) as landmarker:
        init_seconds = time.perf_counter() - init_start
        infer_start = time.perf_counter()
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            frame_height, frame_width = frame.shape[:2]
            last_width, last_height = frame_width, frame_height
            timestamp_ms = int(frame_count * 1000 / fps) if fps else frame_count
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            detection = landmarker.detect_for_video(image, timestamp_ms)
            persons = extract_mediapipe_persons(detection.pose_landmarks, frame_width, frame_height)
            tracked = tracker.select(persons, frame_width, frame_height)
            if tracked is not None:
                poses.append((frame_count, tracked, frame_width, frame_height))
            frame_count += 1
        elapsed_seconds = time.perf_counter() - infer_start
    return frame_count, last_width, last_height, poses, elapsed_seconds, init_seconds


def detect_video_poses(
    video_path: str | Path,
    pose_backend: str | None = None,
    rtmpose_body: Any | None = None,
) -> PoseDetectionResult:
    """Run the selected pose backend across a video and return tracked named pixel joints."""
    backend = resolve_pose_backend(pose_backend)
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise ValueError(f"Could not open video: {video_path}")
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    try:
        if backend == "rtmpose":
            frame_count, width, height, poses, elapsed, init_seconds = _detect_with_rtmpose(
                capture,
                rtmpose_body=rtmpose_body,
            )
        else:
            frame_count, width, height, poses, elapsed, init_seconds = _detect_with_mediapipe(
                capture,
                fps=fps,
            )
    finally:
        capture.release()

    detection_rate = len(poses) / frame_count if frame_count else 0.0
    return PoseDetectionResult(
        backend=backend,
        fps=fps,
        frame_count=frame_count,
        frame_width=width,
        frame_height=height,
        poses=poses,
        detection_rate=detection_rate,
        elapsed_seconds=elapsed,
        init_seconds=init_seconds,
    )


def analyze(
    video_path: str | Path,
    template_name: str = DEFAULT_TEMPLATE_NAME,
    dominant_hand: str = "right",
    pose_backend: str | None = None,
    min_joint_confidence: float = DEFAULT_MIN_JOINT_CONFIDENCE,
) -> dict:
    """Analyze a video and return JSON-serializable detector output."""
    if template_name not in _TEMPLATES:
        raise ValueError(f"Unknown template: {template_name}")
    side = _validate_dominant_hand(dominant_hand)
    reference = load_demo_reference()
    detection = detect_video_poses(video_path, pose_backend=pose_backend)

    detection_rate = detection.detection_rate
    if len(detection.poses) < 5 or detection_rate < 0.3:
        raise ValueError(
            f"Insufficient pose detection: {len(detection.poses)} detected frames out of "
            f"{detection.frame_count} ({detection_rate:.1%})"
        )

    contact_index, wrist_peak = detect_contact_index(
        detection.poses,
        dominant_hand=side,
        min_wrist_confidence=min_joint_confidence,
    )
    contact_frame, contact_joints, contact_width, contact_height = detection.poses[contact_index]
    _check_contact_confidence(
        contact_joints,
        contact_frame=contact_frame,
        dominant_hand=side,
        min_joint_confidence=min_joint_confidence,
    )
    angles = {
        key: round(value, 1)
        for key, value in _frame_angles(
            contact_joints,
            contact_width,
            contact_height,
            dominant_hand=side,
        ).items()
    }
    faults, strengths, recommendations, template_similarity = evaluate_faults(
        angles,
        contact_frame=contact_frame,
        reference=reference,
    )
    technique_score = template_similarity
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
        "video": str(video_path), "fps": detection.fps, "detected_frames": len(detection.poses),
        "detection_rate": round(detection_rate, 4), "contact_frame": contact_frame,
        "shot_type": shot_type, "angles": angles, "technique_score": round(technique_score, 1),
        "template": template_name, "template_similarity": round(template_similarity, 1),
        "reference_label": reference.get("label", "demonstration reference"),
        "faults": faults, "strengths": strengths, "recommendations": recommendations,
    }