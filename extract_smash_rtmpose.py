import json
from pathlib import Path
import cv2
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import savgol_filter
import torch
from rtmlib import Body

COCO_KEYPOINTS = [
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle",
]

COCO_SKELETON = [
    [15, 13], [13, 11], [16, 14], [14, 12], [11, 12],
    [5, 11], [6, 12], [5, 6], [5, 7], [6, 8],
    [7, 9], [8, 10], [1, 2], [0, 1], [0, 2], [1, 3], [2, 4],
]

SIDE_JOINT_TRIPLETS = {
    "right": {
        "shoulder": (12, 6, 8),
        "elbow":    (6, 8, 10),
        "hip":      (6, 12, 14),
        "knee":     (12, 14, 16),
    },
    "left": {
        "shoulder": (11, 5, 7),
        "elbow":    (5, 7, 9),
        "hip":      (5, 11, 13),
        "knee":     (11, 13, 15),
    },
}


def compute_angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    ba = a - b
    bc = c - b
    norm_prod = np.linalg.norm(ba) * np.linalg.norm(bc)
    if norm_prod < 1e-8:
        return np.nan
    cos_theta = np.clip(np.dot(ba, bc) / norm_prod, -1.0, 1.0)
    return float(np.degrees(np.arccos(cos_theta)))


def interpolate_and_smooth(series: np.ndarray, fps: float) -> np.ndarray:
    n = len(series)
    if n == 0 or np.all(np.isnan(series)):
        return series
    idx = np.arange(n)
    valid = ~np.isnan(series)
    filled = np.interp(idx, idx[valid], series[valid])
    win = max(5, int(round(0.18 * fps)) | 1)
    if win > n:
        win = n if n % 2 == 1 else n - 1
    if win < 5:
        return filled
    return savgol_filter(filled, window_length=win, polyorder=2)


def normalize_for_transformer(kpts_xyc: np.ndarray) -> np.ndarray:
    normed = kpts_xyc.copy().astype(np.float32)
    xy = normed[:, :, :2]
    pelvis = 0.5 * (xy[:, 11, :] + xy[:, 12, :])
    shoulder_mid = 0.5 * (xy[:, 5, :] + xy[:, 6, :])
    torso_len = np.linalg.norm(shoulder_mid - pelvis, axis=-1)
    scale = float(np.nanmedian(torso_len))
    if not np.isfinite(scale) or scale < 1e-4:
        scale = 1.0
    normed[:, :, :2] = (xy - pelvis[:, None, :]) / scale
    return normed


def process_clip(video_path: Path, pose_model: Body, handedness: str = "right", conf_thr: float = 0.4) -> dict:
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    frames_xyc = []

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        keypoints, scores = pose_model(frame)
        if len(keypoints) == 0:
            frames_xyc.append(np.full((17, 3), np.nan, dtype=np.float32))
            continue
        best_idx = int(np.argmax(scores.mean(axis=1)))
        xyc = np.concatenate([keypoints[best_idx], scores[best_idx][:, None]], axis=-1)
        frames_xyc.append(xyc)

    cap.release()
    kpts_xyc = np.asarray(frames_xyc, dtype=np.float32)
    T = len(kpts_xyc)

    clean_xyc = kpts_xyc.copy()
    for j in range(17):
        low_conf = np.isnan(clean_xyc[:, j, 2]) | (clean_xyc[:, j, 2] < conf_thr)
        clean_xyc[low_conf, j, :2] = np.nan
        for coord in range(2):
            clean_xyc[:, j, coord] = interpolate_and_smooth(clean_xyc[:, j, coord], fps)
        clean_xyc[:, j, 2] = np.nan_to_num(clean_xyc[:, j, 2], nan=0.0)

    triplets = SIDE_JOINT_TRIPLETS[handedness]
    raw_angles = {name: np.full(T, np.nan) for name in triplets}
    for t in range(T):
        for name, (i1, i2, i3) in triplets.items():
            raw_angles[name][t] = compute_angle_deg(
                clean_xyc[t, i1, :2], clean_xyc[t, i2, :2], clean_xyc[t, i3, :2]
            )

    smooth_angles = {name: interpolate_and_smooth(vals, fps) for name, vals in raw_angles.items()}

    return {
        "clip_name": video_path.stem,
        "fps": fps,
        "num_frames": T,
        "raw_xyc": clean_xyc,
        "transformer_xyc": normalize_for_transformer(clean_xyc),
        "raw_angles": raw_angles,
        "smooth_angles": smooth_angles,
    }


def plot_clip_angles(result: dict, out_dir: Path) -> None:
    t_sec = np.arange(result["num_frames"]) / result["fps"]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
    fig.suptitle(f"RTMPose Reference Joint Angles — {result['clip_name']}", fontsize=13)

    for ax, joint in zip(axes.flat, ["shoulder", "elbow", "hip", "knee"]):
        ax.plot(t_sec, result["raw_angles"][joint], alpha=0.35, label="Raw")
        ax.plot(t_sec, result["smooth_angles"][joint], linewidth=2.0, label="Smoothed")
        ax.set_title(f"{joint.capitalize()} Angle (deg)")
        ax.set_ylabel("Degrees")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="best")

    axes[1, 0].set_xlabel("Time (s)")
    axes[1, 1].set_xlabel("Time (s)")
    plt.tight_layout()
    plt.savefig(out_dir / f"{result['clip_name']}_angles.png", dpi=150)
    plt.close(fig)


def export_transformer_and_coco(results: list[dict], out_dir: Path) -> None:
    N = len(results)
    T_max = max(r["num_frames"] for r in results)

    pose_seq = np.zeros((N, T_max, 17, 3), dtype=np.float32)
    attention_mask = np.zeros((N, T_max), dtype=bool)
    clip_names = []

    coco_dataset = {
        "images": [],
        "annotations": [],
        "categories": [{
            "id": 1,
            "name": "person",
            "keypoints": COCO_KEYPOINTS,
            "skeleton": COCO_SKELETON,
        }],
    }

    img_id = 1
    for i, r in enumerate(results):
        T = r["num_frames"]
        pose_seq[i, :T] = r["transformer_xyc"]
        attention_mask[i, :T] = True
        clip_names.append(r["clip_name"])

        for t in range(T):
            frame_xyc = r["raw_xyc"][t]
            vis = np.where(frame_xyc[:, 2] >= 0.4, 2, 1)
            kpts_coco = np.stack([frame_xyc[:, 0], frame_xyc[:, 1], vis], axis=-1).flatten()
            valid_pts = frame_xyc[frame_xyc[:, 2] >= 0.4, :2]
            if len(valid_pts) > 0:
                x_min, y_min = valid_pts.min(axis=0)
                w, h = (valid_pts.max(axis=0) - [x_min, y_min])
                bbox = [float(x_min), float(y_min), float(w), float(h)]
            else:
                bbox = [0.0, 0.0, 0.0, 0.0]

            coco_dataset["images"].append({
                "id": img_id,
                "file_name": f"{r['clip_name']}/frame_{t:04d}.jpg",
                "clip_name": r["clip_name"],
                "frame_index": t,
                "fps": r["fps"],
            })
            coco_dataset["annotations"].append({
                "id": img_id,
                "image_id": img_id,
                "category_id": 1,
                "bbox": bbox,
                "area": bbox[2] * bbox[3],
                "iscrowd": 0,
                "num_keypoints": int((vis == 2).sum()),
                "keypoints": [round(float(v), 2) for v in kpts_coco],
                "keypoint_scores": [round(float(s), 4) for s in frame_xyc[:, 2]],
            })
            img_id += 1

    np.savez_compressed(
        out_dir / "badminton_rtmpose_transformer.npz",
        pose_seq=pose_seq,
        flat_seq=pose_seq.reshape(N, T_max, 51),
        attention_mask=attention_mask,
        clip_names=np.array(clip_names),
    )

    torch.save(
        {
            "pose_seq": torch.from_numpy(pose_seq),
            "flat_seq": torch.from_numpy(pose_seq.reshape(N, T_max, 51)),
            "attention_mask": torch.from_numpy(attention_mask),
            "clip_names": clip_names,
            "keypoint_names": COCO_KEYPOINTS,
        },
        out_dir / "badminton_rtmpose_transformer.pt",
    )

    with open(out_dir / "rtmpose_coco_annotations.json", "w", encoding="utf-8") as f:
        json.dump(coco_dataset, f, indent=2)


if __name__ == "__main__":
    clip_dir = Path("./trimmed_clips")
    out_dir = Path("./rtmpose_output")
    out_dir.mkdir(parents=True, exist_ok=True)

    pose_estimator = Body(mode="performance", backend="onnxruntime", device="cpu")

    all_results = []
    for video_file in sorted(clip_dir.glob("*.mp4")):
        res = process_clip(video_file, pose_estimator, handedness="right")
        plot_clip_angles(res, out_dir)
        all_results.append(res)
        print(
            f"{res['clip_name']}: {res['num_frames']} frames @ {res['fps']:.1f} fps | "
            f"Max Elbow: {np.nanmax(res['smooth_angles']['elbow']):.1f} deg, "
            f"Max Shoulder: {np.nanmax(res['smooth_angles']['shoulder']):.1f} deg"
        )

    if all_results:
        export_transformer_and_coco(all_results, out_dir)
        print(f"Saved Transformer tensors & COCO JSON to {out_dir.resolve()}")
