"""Unit tests for overhead contact detection, demonstration reference loading, and fault evaluation."""

from pathlib import Path

import pytest

from app.schemas.analysis import AnalysisResult
from app.services import badminton_analysis
from scripts import analyze_badminton_video_rule_based as detector


def _pose(wrist_y: float, shoulder_y: float = 400.0, wrist_conf: float = 0.9) -> dict[str, detector.JointPoint]:
    return {
        "right_shoulder": detector.JointPoint(500.0, shoulder_y, 0.9),
        "right_elbow": detector.JointPoint(500.0, (shoulder_y + wrist_y) / 2.0, 0.9),
        "right_wrist": detector.JointPoint(500.0, wrist_y, wrist_conf),
        "right_hip": detector.JointPoint(500.0, 650.0, 0.9),
        "right_knee": detector.JointPoint(500.0, 820.0, 0.9),
        "right_ankle": detector.JointPoint(500.0, 980.0, 0.9),
    }


def test_detect_contact_index_prefers_highest_confident_overhead_wrist():
    # Simulate a huge fake speed jump / wipe at frame 1 (below shoulder),
    # then a smooth overhead contact peak at frame 4 (above shoulder).
    poses = [
        (0, _pose(wrist_y=600.0), 1000, 1000),
        (1, _pose(wrist_y=900.0), 1000, 1000),  # wipe/drop spike below shoulder
        (2, _pose(wrist_y=350.0), 1000, 1000),  # above shoulder
        (3, _pose(wrist_y=150.0, wrist_conf=0.1), 1000, 1000),  # low conf -> ignored
        (4, _pose(wrist_y=210.0, wrist_conf=0.8), 1000, 1000),  # highest confident overhead
        (5, _pose(wrist_y=280.0, wrist_conf=0.85), 1000, 1000),
    ]
    contact_idx, _local_peak = detector.detect_contact_index(poses, dominant_hand="right")
    assert contact_idx == 4


def test_detect_contact_index_falls_back_to_velocity_when_never_overhead():
    poses = [
        (0, _pose(wrist_y=550.0, shoulder_y=300.0), 1000, 1000),
        (1, _pose(wrist_y=550.0, shoulder_y=300.0), 1000, 1000),
        (2, _pose(wrist_y=400.0, shoulder_y=300.0), 1000, 1000),
        (3, _pose(wrist_y=400.0, shoulder_y=300.0), 1000, 1000),
    ]
    contact_idx, peak = detector.detect_contact_index(poses, dominant_hand="right")
    assert contact_idx == 2
    assert peak == pytest.approx(0.15)


def test_demo_reference_metadata_and_fault_evaluation():
    ref = detector.load_demo_reference()
    assert ref["label"] == "demonstration reference"
    assert ref["source"]["independent_reps"] == 1
    assert set(ref["angles"].keys()) == set(detector._TEMPLATES["demo_reference"].keys())

    # Inside every range -> zero faults, score 100, factual strengths.
    in_range = {
        "elbow_angle": 176.3,
        "shoulder_elevation": 51.7,
        "knee_angle": 178.7,
        "torso_inclination": 15.7,
    }
    faults, strengths, recs, score = detector.evaluate_faults(in_range, contact_frame=107, reference=ref)
    assert faults == []
    assert len(strengths) == 4
    assert len(recs) == 1
    assert score == 100.0

    # Outside range on elbow_angle (low) and torso_inclination (high) -> 2 soft faults + 2 fixes.
    out_of_range = {
        "elbow_angle": 141.3,       # 20 deg below low (161.3)
        "shoulder_elevation": 55.0, # ok
        "knee_angle": 175.0,        # ok
        "torso_inclination": 35.7,  # 10 deg above high (25.7)
    }
    faults, strengths, recs, score = detector.evaluate_faults(out_of_range, contact_frame=107, reference=ref)
    assert [f["fault_code"] for f in faults] == ["LOW_ELBOW_EXTENSION", "HIGH_TORSO_LEAN"]
    assert all(f["type"] == "soft" for f in faults)
    assert all(f["frame"] == 107 for f in faults)
    assert all("demonstration reference" in f["reference_source"] for f in faults)
    assert len(strengths) == 2
    assert len(recs) == 2
    assert score == pytest.approx(100.0 - (20.0 + 10.0) / 4.0 * 2.0)


def test_badminton_analysis_service_maps_faults_without_changing_schema(monkeypatch):
    def fake_analyze(_video_path, template_name):
        assert template_name == "demo_reference"
        return {
            "fps": 50.0,
            "detected_frames": 150,
            "detection_rate": 1.0,
            "contact_frame": 107,
            "shot_type": "FH_CLEAR",
            "angles": {
                "elbow_angle": 140.0,
                "shoulder_elevation": 55.0,
                "knee_angle": 175.0,
                "torso_inclination": 16.0,
            },
            "technique_score": 89.4,
            "template_similarity": 89.4,
            "reference_label": "demonstration reference",
            "faults": [
                {
                    "fault_code": "LOW_ELBOW_EXTENSION",
                    "type": "soft",
                    "description": "Elbow angle at contact was 140.0°.",
                    "frame": 107,
                    "reference_source": "demonstration reference (N=1, heuristic tolerance)",
                }
            ],
            "strengths": ["Knee angle looks good."],
            "recommendations": ["Extend the hitting arm higher."],
        }

    monkeypatch.setattr(badminton_analysis, "analyze", fake_analyze)
    result = badminton_analysis.analyze_badminton_video(Path("dummy.mp4"))
    assert isinstance(result, AnalysisResult)
    assert result.faults[0].fault_code == "LOW_ELBOW_EXTENSION"
    assert result.faults[0].type == "soft"
    assert result.strengths == ["Knee angle looks good."]
    assert result.recommendations == ["Extend the hitting arm higher."]
    assert "demonstration reference" in result.professional_comparison
