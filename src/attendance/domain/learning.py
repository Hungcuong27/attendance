"""BR-7: when a successful check-in may add a new face vector to an employee's profile."""

from dataclasses import dataclass
from enum import StrEnum

import numpy as np


class LearningOutcome(StrEnum):
    LEARN = "learn"
    LOW_SCORE = "low_score"
    LOW_LIVENESS = "low_liveness"
    TOO_SIMILAR = "too_similar"
    FULL = "full"
    REJECTED = "rejected"  # the check-in itself failed on the face


@dataclass(frozen=True)
class LearningPolicy:
    min_score: float
    min_liveness: float
    max_similarity: float
    max_templates: int


def best_score(vectors: np.ndarray, probe: np.ndarray) -> float | None:
    return float((vectors @ probe).max()) if len(vectors) else None


def decide_learning(
    probe: np.ndarray,
    liveness: float,
    anchors: np.ndarray,
    learned: np.ndarray,
    policy: LearningPolicy,
) -> LearningOutcome:
    """`anchors` are the enrolment photos. Trust comes from them alone, never from learned
    vectors, so one wrong vector cannot vouch for the next one."""
    score = best_score(anchors, probe)
    if score is None or score < policy.min_score:
        return LearningOutcome.LOW_SCORE
    if liveness < policy.min_liveness:
        return LearningOutcome.LOW_LIVENESS
    if max(score, best_score(learned, probe) or -1.0) > policy.max_similarity:
        return LearningOutcome.TOO_SIMILAR
    if len(learned) >= policy.max_templates:
        return LearningOutcome.FULL
    return LearningOutcome.LEARN
