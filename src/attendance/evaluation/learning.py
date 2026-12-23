"""Simulates BR-7 on the evaluation photos to choose the learning thresholds.

python -m attendance.evaluation.learning --data data/eval --model models/<file>.onnx

Per person: 3 photos enrol, the next ones arrive as check-ins, the last 5 are held out.
Liveness is not simulated, because the public photos are cropped too tightly for it.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from attendance.adapters.face_models import FaceDetector, FaceRecognizer
from attendance.domain.learning import LearningOutcome, LearningPolicy, decide_learning

ENROLL, HELD_OUT, PER_PERSON = 3, 5, 20
DUPLICATE = 0.97


def embed_folder(folder: Path, detector: FaceDetector, recognizer: FaceRecognizer):
    files = sorted(folder.glob("*.jpg"))
    vectors: list[np.ndarray] = []
    for i in np.random.default_rng(int(folder.name)).permutation(len(files))[: PER_PERSON + 4]:
        image = cv2.imread(str(files[i]))
        faces = detector.detect(image)
        if not faces:
            continue
        vector = recognizer.embed(image, faces[0])
        if all(vector @ v <= DUPLICATE for v in vectors):
            vectors.append(vector)
    return np.stack(vectors[:PER_PERSON]) if len(vectors) >= 12 else None


def simulate(people: list[np.ndarray], threshold: float, policy: LearningPolicy) -> dict:
    anchors = [p[:ENROLL] for p in people]
    learned, wrong, attempts = [], 0, 0
    for i, person in enumerate(people):
        mine = np.empty((0, person.shape[1]), "f4")
        for probe in person[ENROLL:-HELD_OUT]:
            if decide_learning(probe, 1.0, anchors[i], mine, policy) is LearningOutcome.LEARN:
                mine = np.vstack([mine, probe])
        learned.append(mine)
        for j, other in enumerate(people):
            if j != i:
                scores = (other[ENROLL:-HELD_OUT] @ anchors[i].T).max(axis=1)
                wrong += int((scores >= policy.min_score).sum())
                attempts += len(scores)

    def scores(templates):
        same, other = [], []
        for i, mine in enumerate(templates):
            for j, person in enumerate(people):
                best = (person[-HELD_OUT:] @ mine.T).max(axis=1)
                (same if i == j else other).append(best)
        return np.concatenate(same), np.concatenate(other)

    def rates(pair, limit):
        return tuple(float((s >= limit).mean()) for s in pair)

    after_scores = scores([np.vstack([a, m]) for a, m in zip(anchors, learned, strict=True)])
    before = rates(scores(anchors), threshold)
    after = rates(after_scores, threshold)
    # More templates raise every score, so also compare at an unchanged false-accept rate.
    same_far = float(np.quantile(after_scores[1], 1 - before[1]))
    return {
        "learned_per_person": float(np.mean([len(m) for m in learned])),
        "wrong_person_could_teach": wrong / attempts,
        "wrong_attempts": f"{wrong}/{attempts}",
        "accept_before": before[0],
        "accept_after": after[0],
        "false_accept_before": before[1],
        "false_accept_after": after[1],
        "threshold_at_same_false_accept": same_far,
        "accept_after_at_same_false_accept": rates(after_scores, same_far)[0],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--detector", type=Path, default=Path("models/yunet.onnx"))
    parser.add_argument("--threshold", type=float, default=0.35)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    recognizer = FaceRecognizer(args.model, threads=1)
    detector = FaceDetector(args.detector, min_score=0.6)
    folders = sorted(f for f in args.data.iterdir() if f.is_dir())
    with ThreadPoolExecutor(args.workers) as pool:
        found = pool.map(lambda f: embed_folder(f, detector, recognizer), folders)
        people = [p for p in found if p is not None]
    print(len(people), "people")
    for min_score in (0.35, 0.4, 0.45, 0.5, 0.55, 0.6):
        for max_similarity in (0.7, 0.8, 0.9):
            result = simulate(
                people, args.threshold, LearningPolicy(min_score, 0, max_similarity, 10)
            )
            print(
                min_score,
                max_similarity,
                {k: round(v, 5) if isinstance(v, float) else v for k, v in result.items()},
            )


if __name__ == "__main__":
    main()
