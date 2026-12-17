"""Transient preference reaction after a preferred activity commit.

Adapter-owned ephemeral state {pet_id, receipt, expires_at}. Never persisted,
never queued, never restored across reboot. Rollover-safe uint32 compares.
"""
from collections import namedtuple

REACTION_MS = 1500

PreferenceReaction = namedtuple("PreferenceReaction", "pet_id receipt expires_at")


def _u32(value):
    return value & 0xFFFFFFFF


def reaction_active(expires_at, now_ms):
    """True while now is strictly before expires_at (uint32 wrap-safe)."""
    return _u32(now_ms - expires_at) > 0x7FFFFFFF


def refresh_preference_reaction(reaction, now_ms, suppressed=False):
    """Clear when suppressed or expired; never defer to a later window."""
    if reaction is None or suppressed:
        return None
    if not reaction_active(reaction.expires_at, now_ms):
        return None
    return reaction


def offer_preference_reaction(
    previous_summary,
    domain,
    context,
    action,
    *,
    pet_id,
    receipt,
    now_ms,
    committed,
    suppressed,
    current=None,
    duration_ms=REACTION_MS,
):
    """Offer one reaction for a successful preferred-activity receipt.

    Uses the preference summary from *before* the activity. Replay of the same
    receipt does not restart the timer. Failed commits, suppressed care states,
    wrong action/context, or non-learned summaries yield None (or keep current
    on replay only while still active).
    """
    del domain  # reserved for callers that scope by domain; context gates lessons
    if current is not None and current.receipt == receipt:
        return refresh_preference_reaction(current, now_ms, suppressed)
    if not committed or suppressed:
        return None
    if previous_summary is None or previous_summary.state != "learned":
        return None
    if previous_summary.action != action or context != 0:
        return None
    if type(receipt) is not int or receipt < 0:
        return None
    return PreferenceReaction(pet_id, receipt, _u32(now_ms + duration_ms))
