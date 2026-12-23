"""Measures 1:1 verification on a folder of photos, one sub-folder per person.

python -m attendance.evaluation.benchmark --data data/eval --model models/<file>.onnx

People are split in two halves: thresholds are chosen on the first half and every reported
number comes from the second, so the threshold never sees the people it is judged on.
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from attendance.adapters.face_models import FaceDetector, FaceRecognizer
from attendance.adapters.occlusion import add_glasses, add_mask

ENROLL = 5
PROBES = 4
DUPLICATE = 0.97  # near-identical files would make the test look easier than it is
CONDITIONS = ("natural", "glasses", "sunglasses", "mask", "mask+glasses")


def occlude(image, landmarks, condition, rng):
    if "sunglasses" in condition:
        image = add_glasses(image, landmarks, dark=True)
    elif "glasses" in condition:
        image = add_glasses(image, landmarks, dark=False)
    if "mask" in condition:
        color = tuple(int(c) for c in rng.integers(0, 256, 3))
        image = add_mask(image, landmarks, color, top=float(rng.uniform(56, 68)))
    return image


def embed_person(folder: Path, detector: FaceDetector, recognizer: FaceRecognizer):
    rng = np.random.default_rng(int(folder.name))
    files = sorted(folder.glob("*.jpg"))
    kept, vectors = [], []
    for index in rng.permutation(len(files)):
        if len(kept) == ENROLL + PROBES:
            break
        image = cv2.imread(str(files[index]))
        faces = detector.detect(image)
        if not faces:
            continue
        vector = recognizer.embed(image, faces[0])
        if any(vector @ other > DUPLICATE for other in vectors):
            continue
        kept.append((image, faces[0]))
        vectors.append(vector)
    if len(kept) < ENROLL + PROBES:
        return None
    masked = [recognizer.embed(add_mask(i, f.landmarks), f) for i, f in kept[:ENROLL]]
    probes = {}
    for condition in CONDITIONS:
        rows = []
        for image, face in kept[ENROLL:]:
            changed = occlude(image, face.landmarks, condition, rng)
            # Detection runs again on the occluded photo, as it would in production.
            found = detector.detect(changed)
            rows.append(recognizer.embed(changed, found[0]) if found else np.zeros(512, "f4"))
        probes[condition] = np.stack(rows)
    return np.stack(vectors[:ENROLL]), np.stack(masked), probes


def score_all(people, condition):
    """Best score of every probe against every person: (plain, masked) templates."""
    probes = np.concatenate([p[2][condition] for p in people])
    owner = np.repeat(np.arange(len(people)), PROBES)
    plain = np.stack([(probes @ p[0].T).max(axis=1) for p in people], axis=1)
    masked = np.stack([(probes @ p[1].T).max(axis=1) for p in people], axis=1)
    genuine = owner[:, None] == np.arange(len(people))[None]
    return plain, masked, genuine


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--detector", type=Path, default=Path("models/yunet.onnx"))
    parser.add_argument("--far", type=float, default=1e-3, help="Tỷ lệ nhận nhầm mục tiêu")
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()

    recognizer = FaceRecognizer(args.model, threads=1)
    detector = FaceDetector(args.detector, min_score=0.6)
    folders = sorted(f for f in args.data.iterdir() if f.is_dir())
    with ThreadPoolExecutor(args.workers) as pool:
        people = [
            p for p in pool.map(lambda f: embed_person(f, detector, recognizer), folders) if p
        ]
    order = np.random.default_rng(0).permutation(len(people))
    half = len(people) // 2
    calibration = [people[i] for i in order[:half]]
    test = [people[i] for i in order[half:]]

    # One threshold per template kind, from impostors over all conditions pooled.
    pooled = [score_all(calibration, c) for c in CONDITIONS]
    impostor_plain = np.concatenate([p[~g] for p, _, g in pooled])
    impostor_masked = np.concatenate([m[~g] for _, m, g in pooled])
    # A probe may pass through either template kind, so each one gets half the budget.
    t_plain = float(np.quantile(impostor_plain, 1 - args.far / 2))
    t_masked = float(np.quantile(impostor_masked, 1 - args.far / 2))

    report = {
        "model": args.model.name,
        "people": len(people),
        "threshold_plain": round(t_plain, 4),
        "threshold_masked": round(t_masked, 4),
        "conditions": {},
    }
    for condition in CONDITIONS:
        plain, masked, genuine = score_all(test, condition)
        accepted = (plain >= t_plain) | (masked >= t_masked)
        report["conditions"][condition] = {
            "true_accept": round(float(accepted[genuine].mean()), 4),
            "true_accept_without_masked_templates": round(
                float((plain >= t_plain)[genuine].mean()), 4
            ),
            "false_accept": round(float(accepted[~genuine].mean()), 5),
            "genuine_pairs": int(genuine.sum()),
            "impostor_pairs": int((~genuine).sum()),
        }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
