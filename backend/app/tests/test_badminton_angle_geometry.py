"""Unit tests for rule-based badminton angle geometry (hand-made keypoints)."""

import math
from types import SimpleNamespace

import numpy as np
import pytest

from scripts import analyze_badminton_video_rule_based as detector


def _make_landmarks(
    pixel_points: dict[str, tuple[float, float]],
    width: int,
    height: int,
) -> list[SimpleNamespace]:
    """Build a 33-landmark normalized list matching MediaPipe indices."""
    landmarks = [SimpleNamespace(x=0.0, y=0.0, z=0.0) for _ in range(33)]
    for name, (px, py) in pixel_points.items():
        index = detector._LANDMARKS[name]
        landmarks[index] = SimpleNamespace(x=px / width, y=py / height, z=0.0)
    return landmarks


def _side_pose(
    side: str,
    shoulder: tuple[float, float] = (500.0, 300.0),
    elbow: tuple[float, float] = (500.0, 200.0),
    wrist: tuple[float, float] = (500.0, 100.0),
    hip: tuple[float, float] = (500.0, 600.0),
    knee: tuple[float, float] = (500.0, 800.0),
    ankle: tuple[float, float] = (500.0, 1000.0),
) -> dict[str, tuple[float, float]]:
    return {
        f"{side}_shoulder": shoulder,
        f"{side}_elbow": elbow,
        f"{side}_wrist": wrist,
        f"{side}_hip": hip,
        f"{side}_knee": knee,
        f"{side}_ankle": ankle,
    }


def test_upright_torso_is_zero_degrees():
    width, height = 1920, 1080
    landmarks = _make_landmarks(_side_pose("right"), width, height)
    angles = detector._frame_angles(landmarks, width, height)
    assert angles["torso_inclination"] == pytest.approx(0.0, abs=1e-6)


@pytest.mark.parametrize("lean_deg", [30.0, -30.0])
def test_torso_lean_left_and_right_in_pixels(lean_deg: float):
    width, height = 1920, 1080
    hip = (960.0, 700.0)
    length = 300.0
    rad = math.radians(lean_deg)
    shoulder = (hip[0] + length * math.sin(rad), hip[1] - length * math.cos(rad))
    landmarks = _make_landmarks(_side_pose("right", shoulder=shoulder, hip=hip), width, height)

    angles = detector._frame_angles(landmarks, width, height)
    assert angles["torso_inclination"] == pytest.approx(abs(lean_deg), abs=1e-6)


def test_horizontal_torso_is_ninety_degrees():
    width, height = 1920, 1080
    landmarks = _make_landmarks(
        _side_pose("right", shoulder=(800.0, 500.0), hip=(500.0, 500.0)),
        width,
        height,
    )
    angles = detector._frame_angles(landmarks, width, height)
    assert angles["torso_inclination"] == pytest.approx(90.0, abs=1e-6)


def test_arm_straight_up_is_positive_ninety():
    width, height = 1920, 1080
    landmarks = _make_landmarks(
        _side_pose("right", shoulder=(500.0, 400.0), elbow=(500.0, 250.0), wrist=(500.0, 100.0)),
        width,
        height,
    )
    angles = detector._frame_angles(landmarks, width, height)
    assert angles["shoulder_elevation"] == pytest.approx(90.0, abs=1e-6)


@pytest.mark.parametrize(
    ("wrist_offset", "expected"),
    [
        ((100.0, 0.0), 0.0),      # horizontal right
        ((-100.0, 0.0), 0.0),     # horizontal left
        ((100.0, -100.0), 45.0),  # 45 deg up right
        ((-100.0, -100.0), 45.0), # 45 deg up left
        ((100.0, 100.0), -45.0),  # 45 deg down right
        ((-100.0, 100.0), -45.0), # 45 deg down left
        ((0.0, 100.0), -90.0),    # straight down
    ],
)
def test_arm_elevation_sign_and_symmetry(wrist_offset: tuple[float, float], expected: float):
    width, height = 1920, 1080
    shoulder = (960.0, 540.0)
    wrist = (shoulder[0] + wrist_offset[0], shoulder[1] + wrist_offset[1])
    landmarks = _make_landmarks(_side_pose("right", shoulder=shoulder, wrist=wrist), width, height)

    angles = detector._frame_angles(landmarks, width, height)
    assert angles["shoulder_elevation"] == pytest.approx(expected, abs=1e-6)


@pytest.mark.parametrize(("width", "height"), [(1920, 1080), (1080, 1920)])
def test_pixel_conversion_prevents_aspect_ratio_distortion(width: int, height: int):
    # A 100px x 100px right-triangle in pixels must measure 45 deg regardless of aspect ratio.
    hip = (500.0, 600.0)
    shoulder = (600.0, 500.0)
    wrist = (700.0, 400.0)
    elbow = (700.0, 500.0)
    landmarks = _make_landmarks(
        _side_pose("right", shoulder=shoulder, elbow=elbow, wrist=wrist, hip=hip),
        width,
        height,
    )

    angles = detector._frame_angles(landmarks, width, height)
    assert angles["torso_inclination"] == pytest.approx(45.0, abs=1e-6)
    assert angles["shoulder_elevation"] == pytest.approx(45.0, abs=1e-6)
    assert angles["elbow_angle"] == pytest.approx(90.0, abs=1e-6)


def test_elbow_and_knee_angles_straight_and_bent():
    width, height = 1280, 720
    straight = _make_landmarks(_side_pose("right"), width, height)
    angles_straight = detector._frame_angles(straight, width, height)
    assert angles_straight["elbow_angle"] == pytest.approx(180.0, abs=1e-6)
    assert angles_straight["knee_angle"] == pytest.approx(180.0, abs=1e-6)

    bent = _make_landmarks(
        _side_pose(
            "right",
            shoulder=(400.0, 300.0),
            elbow=(400.0, 400.0),
            wrist=(500.0, 400.0),
            hip=(400.0, 500.0),
            knee=(400.0, 650.0),
            ankle=(550.0, 650.0),
        ),
        width,
        height,
    )
    angles_bent = detector._frame_angles(bent, width, height)
    assert angles_bent["elbow_angle"] == pytest.approx(90.0, abs=1e-6)
    assert angles_bent["knee_angle"] == pytest.approx(90.0, abs=1e-6)


def test_degenerate_zero_length_vectors_return_zero():
    width, height = 1280, 720
    same = (500.0, 500.0)
    landmarks = _make_landmarks(
        _side_pose("right", shoulder=same, elbow=same, wrist=same, hip=same, knee=same, ankle=same),
        width,
        height,
    )
    angles = detector._frame_angles(landmarks, width, height)
    assert angles == {
        "elbow_angle": 0.0,
        "shoulder_elevation": 0.0,
        "knee_angle": 0.0,
        "torso_inclination": 0.0,
    }


def test_hip_shoulder_separation_removed_and_template_keys_match():
    width, height = 1280, 720
    landmarks = _make_landmarks(_side_pose("right"), width, height)
    angles = detector._frame_angles(landmarks, width, height)

    assert "hip_shoulder_separation" not in angles
    for template_name, template in detector._TEMPLATES.items():
        assert "hip_shoulder_separation" not in template, template_name
        assert set(template.keys()) == set(angles.keys()), template_name


def test_dominant_hand_selects_matching_side_joints():
    width, height = 1920, 1080
    points = {}
    # Right side: upright torso, arm straight up, straight elbow/knee.
    points.update(
        _side_pose(
            "right",
            shoulder=(800.0, 400.0),
            elbow=(800.0, 250.0),
            wrist=(800.0, 100.0),
            hip=(800.0, 700.0),
            knee=(800.0, 850.0),
            ankle=(800.0, 1000.0),
        )
    )
    # Left side: 45 deg torso lean, arm straight down, 90 deg elbow and knee.
    points.update(
        _side_pose(
            "left",
            shoulder=(500.0, 400.0),
            elbow=(500.0, 500.0),
            wrist=(500.0, 600.0),
            hip=(400.0, 500.0),
            knee=(400.0, 650.0),
            ankle=(550.0, 650.0),
        )
    )
    landmarks = _make_landmarks(points, width, height)

    right_angles = detector._frame_angles(landmarks, width, height, dominant_hand="right")
    left_angles = detector._frame_angles(landmarks, width, height, dominant_hand="left")

    assert right_angles["torso_inclination"] == pytest.approx(0.0, abs=1e-6)
    assert right_angles["shoulder_elevation"] == pytest.approx(90.0, abs=1e-6)
    assert right_angles["elbow_angle"] == pytest.approx(180.0, abs=1e-6)
    assert right_angles["knee_angle"] == pytest.approx(180.0, abs=1e-6)

    assert left_angles["torso_inclination"] == pytest.approx(45.0, abs=1e-6)
    assert left_angles["shoulder_elevation"] == pytest.approx(-90.0, abs=1e-6)
    assert left_angles["elbow_angle"] == pytest.approx(180.0, abs=1e-6)
    assert left_angles["knee_angle"] == pytest.approx(90.0, abs=1e-6)


def test_analyze_uses_dominant_hand_wrist_for_contact_detection(monkeypatch, tmp_path):
    width, height = 1000, 1000
    # 6 frames: right wrist is completely stationary, left wrist jumps sharply at frame 4.
    frames = [np.zeros((height, width, 3), dtype=np.uint8) for _ in range(6)]
    left_wrist_ys = [500.0, 500.0, 500.0, 500.0, 100.0, 100.0]
    pose_frames = [
        _make_landmarks(
            {
                **_side_pose("right", shoulder=(800.0, 300.0), elbow=(800.0, 200.0), wrist=(800.0, 500.0)),
                **_side_pose("left", shoulder=(200.0, 300.0), elbow=(200.0, 200.0), wrist=(200.0, ly)),
            },
            width,
            height,
        )
        for ly in left_wrist_ys
    ]

    model_file = tmp_path / "pose_landmarker_full.task"
    model_file.write_bytes(b"stub")
    video_file = tmp_path / "clip.mp4"
    video_file.write_bytes(b"stub")

    class FakeCapture:
        def __init__(self, _path):
            self._idx = 0

        def isOpened(self):
            return True

        def get(self, _prop):
            return 30.0

        def read(self):
            if self._idx >= len(frames):
                return False, None
            frame = frames[self._idx]
            self._idx += 1
            return True, frame

        def release(self):
            pass

    class FakeLandmarker:
        def __init__(self):
            self._idx = 0

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def detect_for_video(self, _image, _ts):
            lm = pose_frames[self._idx]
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
                PoseLandmarker=SimpleNamespace(
                    create_from_options=lambda _opts: FakeLandmarker()
                ),
            ),
        ),
    )

    monkeypatch.setattr(detector, "MODEL_PATH", model_file)
    monkeypatch.setattr(detector.cv2, "VideoCapture", FakeCapture)
    monkeypatch.setattr(detector.cv2, "cvtColor", lambda frame, _code: frame)
    monkeypatch.setattr(detector, "mp", fake_mp)

    result = detector.analyze(video_file, dominant_hand="left", pose_backend="mediapipe")
    assert result["contact_frame"] == 4
    assert result["angles"]["shoulder_elevation"] == pytest.approx(90.0, abs=0.1)
    assert "hip_shoulder_separation" not in result["angles"]


def test_invalid_frame_size_and_dominant_hand_raise():
    landmarks = _make_landmarks(_side_pose("right"), 1280, 720)
    with pytest.raises(ValueError, match="Frame dimensions must be positive"):
        detector._frame_angles(landmarks, 0, 720)
    with pytest.raises(ValueError, match="Frame dimensions must be positive"):
        detector._frame_angles(landmarks, 1280, -10)
    with pytest.raises(ValueError, match="Invalid dominant_hand"):
        detector._frame_angles(landmarks, 1280, 720, dominant_hand="both")
    with pytest.raises(ValueError, match="Invalid dominant_hand"):
        detector.analyze("nonexistent.mp4", dominant_hand="middle")
