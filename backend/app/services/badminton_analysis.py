"""Adapt the detector's raw result to the existing analysis API contract."""

import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.schemas.analysis import AnalysisResult, Fault
from app.schemas.common import SportType
from scripts.analyze_badminton_video_rule_based import DEFAULT_TEMPLATE_NAME, analyze


def analyze_badminton_video(video_path: Path) -> AnalysisResult:
    raw = analyze(video_path, DEFAULT_TEMPLATE_NAME)
    faults = [Fault(**fault) for fault in raw["faults"]]
    return AnalysisResult(
        analysis_id=str(uuid.uuid4()),
        sport_type=SportType.BADMINTON,
        action_label=raw["shot_type"],
        overall_score=raw["technique_score"],
        professional_comparison=(
            f"Rule-based comparison against the SportsIQ {raw['reference_label']} "
            "(RTMPose lightweight, single permitted smash rep, heuristic tolerance — not a pro average)."
        ),
        metrics={
            "fps": raw["fps"], "detectedFrames": raw["detected_frames"],
            "detectionRate": raw["detection_rate"], "contactFrame": raw["contact_frame"],
            "techniqueScore": raw["technique_score"],
            "templateSimilarity": raw["template_similarity"],
        },
        joint_angles=raw["angles"],
        faults=faults,
        strengths=raw["strengths"],
        recommendations=raw["recommendations"],
        created_at=datetime.now(timezone.utc),
    )