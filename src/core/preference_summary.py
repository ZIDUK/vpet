"""Read-only preference summary over LearningState (SPEC-LIFE-PREF-001).

Declares a learned preference only when at least two actions in the same
domain/context each have count >= 3 and the top mean+bias beats the second
by at least five. Inherited bias without observations never counts as learned.
Does not mutate LearningState, open files, or draw UI.
"""
from collections import namedtuple

from core.learning import ACTIONS, LearningState

PreferenceSummary = namedtuple("PreferenceSummary", "state action observations margin")

MIN_ELIGIBLE_ACTIONS = 2
MIN_OBSERVATIONS = 3
MIN_MARGIN = 5


def summarize_preference(learning, domain, context):
    """Return PreferenceSummary for one domain/context cell row.

    state is 'learned', 'undetermined', or 'unavailable'. action is an int
    only when learned; otherwise None. observations is the preferred action's
    count when there is a top candidate, else 0. margin is best-second score
    among eligible actions, else 0.
    """
    if learning is None:
        return PreferenceSummary("unavailable", None, 0, 0)
    if not isinstance(learning, LearningState):
        raise TypeError("Expected LearningState or None")
    try:
        cells = [learning.estimate(domain, context, action) for action in range(ACTIONS)]
    except ValueError:
        return PreferenceSummary("undetermined", None, 0, 0)

    eligible = []
    for action, cell in enumerate(cells):
        if cell.count >= MIN_OBSERVATIONS:
            score = cell.mean + cell.bias
            eligible.append((score, action, cell.count))

    if len(eligible) < MIN_ELIGIBLE_ACTIONS:
        best_count = max((c for _, _, c in eligible), default=0)
        return PreferenceSummary("undetermined", None, best_count, 0)

    # Highest score first; lowest action id breaks ties for the preferred slot.
    eligible.sort(key=lambda item: (-item[0], item[1]))
    best_score, best_action, best_count = eligible[0]
    second_score = eligible[1][0]
    margin = best_score - second_score
    if margin >= MIN_MARGIN:
        return PreferenceSummary("learned", best_action, best_count, margin)
    return PreferenceSummary("undetermined", None, best_count, margin)


def preference_display_label(
    summary,
    labels,
    *,
    undetermined="---",
    unavailable="N/A",
):
    """Map a preference summary to the Preferences page label string."""
    if summary is None or summary.state == "unavailable":
        return unavailable
    if summary.state == "learned" and summary.action is not None:
        if 0 <= summary.action < len(labels):
            return labels[summary.action]
    return undetermined
