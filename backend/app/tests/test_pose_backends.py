"""Unit tests for RTMPose/MediaPipe backends, tracking, confidence checks, and comparison script."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from scripts import analyze_badminton_video_rule_based as detector
from scripts import compare_pose_backends as compare


def _coco_array(
    person_joints: list[dict[str, tuple[float, float, float]]],
) -> tuple[np.ndarray, np.ndarray]:
    """Build (N, 17, 2) keypoints and (N, 17) scores arrays from named (x, y, conf) dicts."""
    keypoints = np.zeros((len(person_joints), 17, 2), dtype=float)
    scores = np.zeros((len(person_joints), 17), dtype=float)
    for person_idx, joints in enumerate(person_joints):
        for name, (x, y, conf) in joints.items():
            coco_idx = detector._COCO_LANDMARKS[name]
            keypoints[person_idx, coco_idx] = (x, y)
            scores[person_idx, coco_idx] = conf
    return keypoints, scores


def _full_side_joints(
    x_base: float,
    wrist_y: float = 100.0,
    conf: float = 0.9,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Build a valid upright 12-joint pose centered at x_base."""
    joints: dict[str, tuple[float, float, float]] = {}
    for side, dx in (("left", -30.0 * scale), ("right", 30.0 * scale)):
        joints[f"{side}_shoulder"] = (x_base + dx, 300.0 * scale, conf)
        joints[f"{side}_elbow"] = (x_base + dx, 200.0 * scale, conf)
        joints[f"{side}_wrist"] = (x_base + dx, wrist_y, conf)
        joints[f"{side}_hip"] = (x_base + dx, 600.0 * scale, conf)
        joints[f"{side}_knee"] = (x_base + dx, 800.0 * scale, conf)
        joints[f"{side}_ankle"] = (x_base + dx, 1000.0 * scale, conf)
    return joints


class _FakeCapture:
    def __init__(self, frames: list[np.ndarray], fps: float = 30.0):
        self._frames = frames
        self._fps = fps
        self._idx = 0

    def isOpened(self):
        return True

    def get(self, _prop):
        return self._fps

    def read(self):
        if self._idx >= len(self._frames):
            return False, None
        frame = self._frames[self._idx]
        self._idx += 1
        return True, frame

    def release(self):
        pass


def test_resolve_pose_backend_env_var(monkeypatch):
    monkeypatch.delenv("POSE_BACKEND", raising=False)
    assert detector.resolve_pose_backend() == "rtmpose"

    monkeypatch.setenv("POSE_BACKEND", " MediaPipe ")
    assert detector.resolve_pose_backend() == "mediapipe"

    monkeypatch.setenv("POSE_BACKEND", "RTMPOSE")
    assert detector.resolve_pose_backend() == "rtmpose"

    assert detector.resolve_pose_backend("mediapipe") == "mediapipe"

    monkeypatch.setenv("POSE_BACKEND", "openpose")
    with pytest.raises(ValueError, match="Invalid POSE_BACKEND"):
        detector.resolve_pose_backend()


def test_coco_landmark_mapping_and_pixel_extraction():
    expected_indices = {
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
    assert detector._COCO_LANDMARKS == expected_indices

    kpts, scores = _coco_array([_full_side_joints(500.0, wrist_y=123.0, conf=0.87)])
    persons = detector.extract_rtmpose_persons(kpts, scores)
    assert len(persons) == 1
    joints = persons[0]
    assert set(joints.keys()) == set(detector.REQUIRED_JOINT_NAMES)
    assert joints["right_wrist"] == detector.JointPoint(x=530.0, y=123.0, confidence=0.87)
    assert joints["left_shoulder"] == detector.JointPoint(x=470.0, y=300.0, confidence=0.87)


def test_extract_rtmpose_empty_arrays_returns_empty():
    assert detector.extract_rtmpose_persons(np.empty((0, 17, 2)), np.empty((0, 17))) == []


def test_extract_mediapipe_persons_returns_pixel_coords_and_confidence():
    landmarks = [SimpleNamespace(x=0.0, y=0.0, z=0.0, visibility=0.1, presence=0.2) for _ in range(33)]
    landmarks[16] = SimpleNamespace(x=0.5, y=0.25, z=0.0, visibility=0.88, presence=0.95)
    landmarks[12] = SimpleNamespace(x=0.5, y=0.5, z=0.0, visibility=None, presence=0.72)

    persons = detector.extract_mediapipe_persons([landmarks], frame_width=1920, frame_height=1080)
    assert len(persons) == 1
    assert set(persons[0].keys()) == set(detector.REQUIRED_JOINT_NAMES)
    assert persons[0]["right_wrist"] == detector.JointPoint(x=960.0, y=270.0, confidence=0.88)
    assert persons[0]["right_shoulder"] == detector.JointPoint(x=960.0, y=540.0, confidence=0.72)


def test_player_tracker_starts_with_largest_and_tracks_across_frames():
    tracker = detector.PlayerTracker()
    small_left = {
        name: detector.JointPoint(x, y, conf)
        for name, (x, y, conf) in _full_side_joints(150.0, wrist_y=400.0, scale=0.4).items()
    }
    big_right = {
        name: detector.JointPoint(x, y, conf)
        for name, (x, y, conf) in _full_side_joints(800.0, wrist_y=100.0, scale=1.0).items()
    }

    # Index 0 is small, index 1 is largest -> picks big_right.
    first = tracker.select([small_left, big_right], frame_width=1280, frame_height=1080)
    assert first is big_right

    # Frame 2: tracked player moves slightly; a huge distractor appears far left.
    big_right_moved = {
        name: detector.JointPoint(x, y, conf)
        for name, (x, y, conf) in _full_side_joints(840.0, wrist_y=110.0, scale=1.0).items()
    }
    huge_distractor = {
        name: detector.JointPoint(x, y, conf)
        for name, (x, y, conf) in _full_side_joints(100.0, wrist_y=100.0, scale=1.4).items()
    }
    second = tracker.select([huge_distractor, big_right_moved], frame_width=1280, frame_height=1080)
    assert second is big_right_moved

    # Frame 3: only a far-away person is visible -> returns None instead of jumping.
    third = tracker.select([huge_distractor], frame_width=1280, frame_height=1080)
    assert third is None


def test_analyze_default_uses_rtmpose_and_normalizes_wrist_y(monkeypatch, tmp_path):
    monkeypatch.delenv("POSE_BACKEND", raising=False)
    monkeypatch.setattr(detector, "_RTMPOSE_BODY", None)

    width, height = 1920, 1080
    frames = [np.zeros((height, width, 3), dtype=np.uint8) for _ in range(6)]
    # Wrist jumps by 15% of frame height (162 px > 0.08 * 1080 = 86.4 px) at frame 3.
    wrist_ys = [540.0, 540.0, 540.0, 378.0, 378.0, 378.0]
    outputs = []
    for wy in wrist_ys:
        person = _full_side_joints(960.0, wrist_y=wy, conf=0.9)
        outputs.append(_coco_array([person]))

    body_calls = []

    class FakeBody:
        def __init__(self):
            self._idx = 0

        def __call__(self, _frame):
            out = outputs[self._idx]
            self._idx += 1
            return out

    def fake_create():
        body_calls.append(True)
        return FakeBody()

    video_file = tmp_path / "clip.mp4"
    video_file.write_bytes(b"stub")
    monkeypatch.setattr(detector, "_create_rtmpose_body", fake_create)
    monkeypatch.setattr(detector.cv2, "VideoCapture", lambda _p: _FakeCapture(frames))

    result = detector.analyze(video_file)
    assert body_calls == [True]
    assert result["contact_frame"] == 3
    assert result["detected_frames"] == 6
    assert result["detection_rate"] == 1.0
    assert result["shot_type"] == "STICK_SMASH"
    assert result["angles"]["torso_inclination"] == pytest.approx(0.0, abs=0.1)


def test_analyze_fails_clearly_on_low_confidence_at_contact(monkeypatch, tmp_path):
    monkeypatch.setenv("POSE_BACKEND", "rtmpose")
    monkeypatch.setattr(detector, "_RTMPOSE_BODY", None)

    width, height = 1280, 720
    frames = [np.zeros((height, width, 3), dtype=np.uint8) for _ in range(6)]
    outputs = []
    for idx, wy in enumerate([500.0, 500.0, 500.0, 180.0, 200.0, 200.0]):
        person = _full_side_joints(640.0, wrist_y=wy, conf=0.9, scale=0.7)
        if idx == 3:
            # Wrist is confident enough to select frame 3 as overhead contact,
            # while elbow and knee are low confidence so angle calculation must fail clearly.
            person["right_elbow"] = (person["right_elbow"][0], person["right_elbow"][1], 0.25)
            person["right_knee"] = (person["right_knee"][0], person["right_knee"][1], 0.12)
            # Non-dominant wrist can be 0 without causing an error when right is checked.
            person["left_wrist"] = (person["left_wrist"][0], wy, 0.05)
        outputs.append(_coco_array([person]))

    class FakeBody:
        def __init__(self):
            self._idx = 0

        def __call__(self, _frame):
            out = outputs[self._idx]
            self._idx += 1
            return out

    video_file = tmp_path / "clip.mp4"
    video_file.write_bytes(b"stub")
    monkeypatch.setattr(detector, "_create_rtmpose_body", lambda: FakeBody())
    monkeypatch.setattr(detector.cv2, "VideoCapture", lambda _p: _FakeCapture(frames))

    with pytest.raises(ValueError, match="Insufficient pose detection: low joint confidence at contact frame 3"):
        detector.analyze(video_file, min_joint_confidence=0.3)


def test_compare_script_writes_overlay_contact_png_and_summary(monkeypatch, tmp_path):
    width, height = 640, 480
    frames = [np.zeros((height, width, 3), dtype=np.uint8) for _ in range(6)]
    wrist_ys = [300.0, 300.0, 300.0, 120.0, 120.0, 120.0]

    # Pre-populate RTMPose & MediaPipe fake detections cleanly.
    rtmpose_outputs = [_coco_array([_full_side_joints(320.0, wrist_y=wy, conf=0.9, scale=0.4)]) for wy in wrist_ys]
    mp_landmarks = []
    for wy in wrist_ys:
        lm = [SimpleNamespace(x=0.0, y=0.0, z=0.0, visibility=0.9, presence=0.9) for _ in range(33)]
        for name, (x, y, conf) in _full_side_joints(320.0, wrist_y=wy, conf=0.8, scale=0.4).items():
            lm[detector._LANDMARKS[name]] = SimpleNamespace(
                x=x / width, y=y / height, z=0.0, visibility=conf, presence=conf
            )
        mp_landmarks.append(lm)

    class FakeBody:
        def __init__(self):
            self._idx = 0

        def __call__(self, _frame):
            out = rtmpose_outputs[self._idx]
            self._idx += 1
            return out

    class FakeLandmarker:
        def __init__(self):
            self._idx = 0

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def detect_for_video(self, _image, _ts):
            lm = mp_landmarks[self._idx]
            self._idx += 1
            return SimpleNamespace(pose_landmarks=[lm])

    fake_mp = SimpleNamespace(
        ImageFormat=SimpleNamespace(SRGB=1),
        Image=lambda image_format, data: data,
        tasks=SimpleNamespace(
            BaseOptions=lambda model_asset_path: model_asset_path,
            vision=SimpleNamespace(
                RunningMode=SimpleNamespace(VIDEO=1),
                PoseLandmarkerOptions=lambda **kwargs: kwargs,
                PoseLandmarker=SimpleNamespace(create_from_options=lambda _opts: FakeLandmarker()),
            ),
        ),
    )

    model_file = tmp_path / "pose_landmarker_full.task"
    model_file.write_bytes(b"stub")
    clip_file = tmp_path / "sample.mp4"
    clip_file.write_bytes(b"stub")
    out_dir = tmp_path / "out"

    monkeypatch.setattr(detector, "MODEL_PATH", model_file)
    monkeypatch.setattr(detector, "mp", fake_mp)
    monkeypatch.setattr(detector, "_RTMPOSE_BODY", None)
    monkeypatch.setattr(detector, "_create_rtmpose_body", lambda: FakeBody())
    monkeypatch.setattr(detector.cv2, "VideoCapture", lambda _p: _FakeCapture(frames))
    monkeypatch.setattr(detector.cv2, "cvtColor", lambda frame, _code: frame)
    monkeypatch.setattr(compare.cv2, "VideoCapture", lambda _p: _FakeCapture(frames))

    results = compare.run_comparison([clip_file], out_dir, ["rtmpose", "mediapipe"], contact_window=1)
    assert len(results) == 2

    summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
    by_backend = {row["backend"]: row for row in summary}
    assert set(by_backend.keys()) == {"rtmpose", "mediapipe"}

    for backend, expected_conf in (("rtmpose", 0.9), ("mediapipe", 0.8)):
        row = by_backend[backend]
        assert row["detection_rate"] == 1.0
        assert row["contact_frame"] == 3
        assert row["wrist_confidence_at_contact"] == pytest.approx(expected_conf)
        assert row["mean_wrist_confidence_near_contact"] == pytest.approx(expected_conf)
        assert row["seconds_per_clip"] >= 0.0
        assert row["contact_error"] is None
        assert (out_dir / "sample" / f"{backend}_overlay.mp4").exists()
        contact_png = out_dir / "sample" / f"{backend}_contact_frame_3.png"
        assert contact_png.exists()
        assert row["contact_frame_image"] == str(contact_png)
