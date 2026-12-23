import numpy as np
import pytest

from attendance.domain.learning import LearningOutcome, LearningPolicy, decide_learning

POLICY = LearningPolicy(min_score=0.5, min_liveness=0.9, max_similarity=0.8, max_templates=2)
PROBE = np.array([1.0, 0.0])
NOTHING = np.empty((0, 2))


def at_cosine(*values: float) -> np.ndarray:
    return np.array([[v, np.sqrt(1 - v**2)] for v in values])


@pytest.mark.parametrize(
    ("anchor", "learned", "liveness", "expected"),
    [
        (0.6, NOTHING, 0.95, LearningOutcome.LEARN),
        (0.49, NOTHING, 0.95, LearningOutcome.LOW_SCORE),
        (0.6, NOTHING, 0.89, LearningOutcome.LOW_LIVENESS),
        (0.81, NOTHING, 0.95, LearningOutcome.TOO_SIMILAR),
        (0.6, at_cosine(0.81), 0.95, LearningOutcome.TOO_SIMILAR),
        (0.6, at_cosine(0.1, 0.2), 0.95, LearningOutcome.FULL),
        # A learned vector matching well must not make up for a weak enrolment match.
        (0.4, at_cosine(0.79), 0.95, LearningOutcome.LOW_SCORE),
    ],
)
def test_learning_decision(anchor, learned, liveness, expected):
    assert decide_learning(PROBE, liveness, at_cosine(anchor), learned, POLICY) is expected
