"""FR-6: template learning in observation mode.

Vectors that would be learned are stored, and every attempt records what they would have
changed. Nothing here influences whether a check-in is accepted.
"""

from datetime import datetime

from attendance.domain.learning import (
    LearningOutcome,
    LearningPolicy,
    best_score,
    decide_learning,
)
from attendance.domain.rules import Policy, Templates
from attendance.services.ports import Probe, Repository


def observe(
    employee_id: int,
    probe: Probe,
    templates: Templates,
    accepted: bool,
    now: datetime,
    *,
    model: str,
    policy: Policy,
    learning: LearningPolicy,
    repository: Repository,
) -> None:
    learned = repository.get_learned(employee_id, model)
    learned_score = best_score(learned, probe.embedding)
    outcome = LearningOutcome.REJECTED
    if accepted:
        outcome = decide_learning(
            probe.embedding, probe.liveness, templates.plain, learned, learning
        )
    repository.add_observation(
        employee_id,
        now,
        outcome,
        float((templates.plain @ probe.embedding).max()),
        learned_score,
        accepted or (learned_score is not None and learned_score >= policy.match_threshold),
    )
    if outcome is LearningOutcome.LEARN:
        repository.add_learned(employee_id, model, probe.embedding, now)
