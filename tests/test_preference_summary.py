"""AC-LIFE-PREF-001: portable preference summary over LearningState."""
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _fill(state, domain, context, action, reward, times, sequence_start):
    seq = sequence_start
    for _ in range(times):
        assert state.record(seq, domain, context, action, reward)
        seq += 1
    return seq


@pytest.fixture
def learning_type():
    from core.learning import LearningState
    return LearningState


def test_evidence_threshold_and_margin(learning_type):
    from core.preference_summary import summarize_preference

    state = learning_type()
    seq = 1
    seq = _fill(state, 0, 0, 0, 20, 3, seq)
    seq = _fill(state, 0, 0, 1, 15, 3, seq)
    learned = summarize_preference(state, 0, 0)
    assert learned.state == "learned"
    assert learned.action == 0
    assert learned.observations == 3
    assert learned.margin == 5

    tight = learning_type()
    seq = 1
    seq = _fill(tight, 0, 0, 0, 20, 3, seq)
    seq = _fill(tight, 0, 0, 1, 16, 3, seq)
    assert summarize_preference(tight, 0, 0).state == "undetermined"

    short = learning_type()
    seq = 1
    seq = _fill(short, 0, 0, 0, 20, 3, seq)
    seq = _fill(short, 0, 0, 1, 15, 2, seq)
    assert summarize_preference(short, 0, 0).state == "undetermined"

    empty = learning_type()
    assert summarize_preference(empty, 0, 0).state == "undetermined"

    tied = learning_type()
    seq = 1
    seq = _fill(tied, 0, 0, 0, 20, 3, seq)
    seq = _fill(tied, 0, 0, 1, 20, 3, seq)
    assert summarize_preference(tied, 0, 0).state == "undetermined"

    parent = learning_type()
    seq = 1
    seq = _fill(parent, 0, 0, 0, 100, 3, seq)
    child = learning_type.inherited(parent, parent)
    assert child.estimate(0, 0, 0).count == 0
    assert child.estimate(0, 0, 0).bias != 0
    assert summarize_preference(child, 0, 0).state == "undetermined"

    combat = learning_type()
    seq = 1
    seq = _fill(combat, 1, 0, 0, 20, 3, seq)
    seq = _fill(combat, 1, 0, 1, 10, 3, seq)
    seq = _fill(combat, 1, 1, 2, 100, 3, seq)  # technique lessons context 1
    summary = summarize_preference(combat, 1, 0)
    assert summary.state == "learned" and summary.action == 0
    assert summarize_preference(combat, 0, 0).state == "undetermined"

    assert summarize_preference(None, 0, 0).state == "unavailable"
    assert summarize_preference(None, 0, 0).action is None


def test_python_cpp_vectors_match(learning_type, tmp_path):
    from core.preference_summary import summarize_preference

    header = ROOT / "firmware/t-display/lib/vpet_core/src/vpet/PreferenceSummary.h"
    assert header.is_file(), "portable C++ preference summary is absent"
    binary = tmp_path / "preference_summary_trace"
    built = subprocess.run([
        "c++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic",
        "-I", str(header.parents[1]),
        str(ROOT / "tests/preference_summary_trace.cpp"),
        "-o", str(binary),
    ], capture_output=True, text=True, timeout=60)
    assert built.returncode == 0, built.stderr

    cases = []
    # learned 20 vs 15
    a = learning_type()
    seq = 1
    seq = _fill(a, 0, 0, 0, 20, 3, seq)
    seq = _fill(a, 0, 0, 1, 15, 3, seq)
    cases.append(a)
    # undetermined margin
    b = learning_type()
    seq = 1
    seq = _fill(b, 0, 0, 0, 20, 3, seq)
    seq = _fill(b, 0, 0, 1, 16, 3, seq)
    cases.append(b)
    # unavailable path is Python-only (null); empty state for C++
    cases.append(learning_type())

    commands, expected = [], []
    for state in cases:
        wire = state.encode()
        summary = summarize_preference(state, 0, 0)
        commands.append(f"summarize {wire} 0 0")
        action = -1 if summary.action is None else summary.action
        expected.append(
            f"{summary.state} {action} {summary.observations} {summary.margin}"
        )

    result = subprocess.run(
        [str(binary)], input="\n".join(commands) + "\n",
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().splitlines() == expected
