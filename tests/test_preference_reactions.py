"""AC-LIFE-PREF-002 / AC-LIFE-PREF-003: reaction + read-only preference consult."""
from pathlib import Path
import copy
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _fill(state, domain, context, action, reward, times, sequence_start):
    seq = sequence_start
    for _ in range(times):
        assert state.record(seq, domain, context, action, reward)
        seq += 1
    return seq


def _learned_training(learning_type):
    state = learning_type()
    seq = 1
    seq = _fill(state, 0, 0, 0, 20, 3, seq)
    seq = _fill(state, 0, 0, 1, 15, 3, seq)
    return state


@pytest.fixture
def learning_type():
    from core.learning import LearningState
    return LearningState


def test_commit_replay_priority_and_rollover(learning_type):
    from core.preference_summary import summarize_preference
    from core.preference_reaction import (
        REACTION_MS,
        offer_preference_reaction,
        refresh_preference_reaction,
    )

    policy = _learned_training(learning_type)
    before = summarize_preference(policy, 0, 0)
    assert before.state == "learned" and before.action == 0

    offered = offer_preference_reaction(
        before, domain=0, context=0, action=0,
        pet_id="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", receipt=7, now_ms=1000,
        committed=True, suppressed=False,
    )
    assert offered is not None
    assert offered.pet_id.endswith("a" * 8)
    assert offered.receipt == 7
    assert offered.expires_at == 1000 + REACTION_MS
    assert refresh_preference_reaction(offered, 1000 + REACTION_MS - 1, False) is offered
    assert refresh_preference_reaction(offered, 1000 + REACTION_MS, False) is None

    assert offer_preference_reaction(
        before, 0, 0, 0, pet_id="a", receipt=8, now_ms=0,
        committed=False, suppressed=False,
    ) is None
    assert offer_preference_reaction(
        before, 0, 0, 0, pet_id="a", receipt=8, now_ms=0,
        committed=True, suppressed=True,
    ) is None
    assert offer_preference_reaction(
        before, 0, 0, 1, pet_id="a", receipt=8, now_ms=0,
        committed=True, suppressed=False,
    ) is None  # not the preferred action
    assert offer_preference_reaction(
        before, 0, 1, 0, pet_id="a", receipt=8, now_ms=0,
        committed=True, suppressed=False,
    ) is None  # technique lessons context

    # Replay of the same receipt does not restart the timer.
    replay = offer_preference_reaction(
        before, 0, 0, 0, pet_id=offered.pet_id, receipt=7, now_ms=1200,
        committed=True, suppressed=False, current=offered,
    )
    assert replay is not None and replay.expires_at == offered.expires_at

    # Priority need clears an active reaction; it is not deferred.
    assert refresh_preference_reaction(offered, 1100, suppressed=True) is None

    # Boot / empty current: restore path never invents a reaction.
    assert refresh_preference_reaction(None, 0, False) is None

    # uint32 rollover: still visible just before expiry across wrap.
    near = 0xFFFFFFFA
    wrap = offer_preference_reaction(
        before, 0, 0, 0, pet_id="a", receipt=9, now_ms=near,
        committed=True, suppressed=False,
    )
    assert wrap.expires_at == (near + REACTION_MS) & 0xFFFFFFFF
    assert refresh_preference_reaction(wrap, near + 10, False) is wrap
    assert refresh_preference_reaction(wrap, wrap.expires_at, False) is None

    # Stats/policy unchanged by reaction helpers (no LearningState mutation).
    encoded = policy.encode()
    offer_preference_reaction(
        before, 0, 0, 0, pet_id="a", receipt=10, now_ms=50,
        committed=True, suppressed=False,
    )
    assert policy.encode() == encoded


def test_summary_switch_is_read_only(learning_type):
    from core.preference_summary import summarize_preference, preference_display_label

    a = _learned_training(learning_type)
    b = learning_type()
    seq = 1
    seq = _fill(b, 1, 0, 2, 40, 3, seq)
    seq = _fill(b, 1, 0, 1, 10, 3, seq)

    a_bytes = a.encode()
    b_bytes = b.encode()
    a_seq = a.last_sequence
    b_seq = b.last_sequence

    labels = ("ATTACK", "DEFENSE", "SPEED", "HP", "MP", "BRAIN")
    sa = summarize_preference(a, 0, 0)
    sb = summarize_preference(b, 1, 0)
    assert preference_display_label(sa, labels) == "ATTACK"
    assert preference_display_label(sb, ("STRIKE", "FLAME", "GUARD", "BURST", "INFERNO")) == "GUARD"
    assert preference_display_label(summarize_preference(a, 1, 0), labels) == "---"
    assert preference_display_label(summarize_preference(None, 0, 0), labels) == "N/A"
    assert preference_display_label(
        summarize_preference(None, 0, 0), labels, unavailable="N/D"
    ) == "N/D"

    # A → B → A consult does not mutate encodings or advance sequences.
    for learning, domain in ((a, 0), (b, 1), (a, 0)):
        summarize_preference(learning, domain, 0)
    assert a.encode() == a_bytes and b.encode() == b_bytes
    assert a.last_sequence == a_seq and b.last_sequence == b_seq

    # Absent resident policy never borrows the other individual.
    missing = summarize_preference(None, 0, 0)
    assert missing.state == "unavailable"
    assert preference_display_label(missing, labels) != preference_display_label(sa, labels)

    # Contrary outcomes can change preference via LearningState itself.
    seq = a.next_sequence
    for _ in range(6):
        assert a.record(seq, 0, 0, 1, 100)
        seq += 1
    flipped = summarize_preference(a, 0, 0)
    assert flipped.state == "learned" and flipped.action == 1

    # Evolution/identity: inherited child does not inherit parent's learned counts.
    child = learning_type.inherited(a, a)
    assert child.last_sequence == 0
    assert summarize_preference(child, 0, 0).state == "undetermined"
    assert a.encode() != a_bytes  # parent changed by records above — intentional
    # Child summary independent of a missing policy placeholder.
    assert preference_display_label(summarize_preference(child, 0, 0), labels) == "---"


def test_python_cpp_reaction_vectors_match(learning_type, tmp_path):
    from core.preference_summary import summarize_preference
    from core.preference_reaction import offer_preference_reaction, refresh_preference_reaction

    header = ROOT / "firmware/t-display/lib/vpet_core/src/vpet/PreferenceReaction.h"
    assert header.is_file(), "portable C++ preference reaction is absent"
    binary = tmp_path / "preference_reaction_trace"
    built = subprocess.run([
        "c++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic",
        "-I", str(header.parents[1]),
        str(ROOT / "tests/preference_reaction_trace.cpp"),
        "-o", str(binary),
    ], capture_output=True, text=True, timeout=60)
    assert built.returncode == 0, built.stderr

    policy = _learned_training(learning_type)
    before = summarize_preference(policy, 0, 0)
    commands, expected = [], []

    def add(op, *args, expect):
        commands.append(" ".join(map(str, (op,) + args)))
        expected.append(expect)

    offered = offer_preference_reaction(
        before, 0, 0, 0, pet_id="pet", receipt=3, now_ms=10,
        committed=True, suppressed=False,
    )
    add("offer", before.action, 0, 0, 0, 3, 10, 1, 0, -1, 0,
        expect=f"1 {offered.receipt} {offered.expires_at}")
    add("refresh", offered.expires_at, offered.expires_at - 1, 0,
        expect="1")
    add("refresh", offered.expires_at, offered.expires_at, 0,
        expect="0")
    add("offer", before.action, 0, 0, 0, 3, 10, 0, 0, -1, 0, expect="0 0 0")
    add("offer", before.action, 0, 0, 0, 4, 10, 1, 1, -1, 0, expect="0 0 0")
    near = 0xFFFFFFFA
    wrap = offer_preference_reaction(
        before, 0, 0, 0, pet_id="pet", receipt=5, now_ms=near,
        committed=True, suppressed=False,
    )
    add("offer", before.action, 0, 0, 0, 5, near, 1, 0, -1, 0,
        expect=f"1 {wrap.receipt} {wrap.expires_at}")

    result = subprocess.run(
        [str(binary)], input="\n".join(commands) + "\n",
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().splitlines() == expected
