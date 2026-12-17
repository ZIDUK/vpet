"""Headless sim validation for SPEC-LIFE-PREF-001 Preferences + reaction.

Never flashes hardware. Writes PNGs under out/life-pref-sim/ and exits non-zero
on contract failure.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from core.learning import LearningState
from core.pet import Pet
from core.preference_reaction import REACTION_MS, offer_preference_reaction, refresh_preference_reaction
from core.preference_summary import preference_display_label, summarize_preference
from core.profile import PetProfile
from core.collection import Collection
from core.training import batch_commit, training_index_for
from scripts.collection_session import CollectionSession
from scripts.collection_renderer import render_collection
from scripts.sim_services import SimulatorServices


OUT = ROOT / "out" / "life-pref-sim"
BUILD = ROOT / "build-tdisplay"
LABELS_ES = ("ATAQUE", "DEFENSA", "VELOCIDAD", "VIDA", "MP", "MENTE")


def _fill(state: LearningState, domain, context, action, reward, times, seq):
    for _ in range(times):
        assert state.record(seq, domain, context, action, reward)
        seq += 1
    return seq


def _pet_with_learned_training():
    pet = Pet(species="rookie", state="live")
    pet.profile = PetProfile.from_words((1, 2, 3, 4))
    pet.stats.update(h=90, e=90, p=90)
    pet.language = "ES"
    seq = 1
    seq = _fill(pet.learning, 0, 0, 0, 20, 3, seq)
    seq = _fill(pet.learning, 0, 0, 1, 15, 3, seq)
    return pet


def check_labels():
    pet = _pet_with_learned_training()
    learned = summarize_preference(pet.learning, 0, 0)
    assert learned.state == "learned" and learned.action == 0
    assert preference_display_label(learned, LABELS_ES) == "ATAQUE"
    assert preference_display_label(summarize_preference(None, 0, 0), LABELS_ES) == "N/A"
    empty = LearningState()
    assert preference_display_label(summarize_preference(empty, 0, 0), LABELS_ES) == "---"
    print("labels: OK")


def check_reaction_via_training():
    pet = _pet_with_learned_training()
    before = summarize_preference(pet.learning, 0, 0)
    assert before.action == 0  # ATAQUE / off
    pet._mono_ms = 5000
    # Prefer action 0 = training_index for "off" (attack)
    from core.training import TRAINING_TYPES
    stat = next(t["stat"] for t in TRAINING_TYPES if training_index_for(t["stat"]) == 0)
    summary = batch_commit(pet, stat, 1, lambda p: True, learn=True)
    assert summary["reps"] == 1
    reaction = getattr(pet, "_preference_reaction", None)
    assert reaction is not None, "preferred training commit must offer reaction"
    assert reaction.receipt == 7  # next after 6 setup records
    assert reaction.expires_at == (5000 + REACTION_MS) & 0xFFFFFFFF
    assert refresh_preference_reaction(reaction, 5000 + REACTION_MS - 1, False) is reaction
    assert refresh_preference_reaction(reaction, 5000 + REACTION_MS, False) is None
    # Suppress clears
    live = offer_preference_reaction(
        before, 0, 0, 0, pet_id=pet.profile.pet_id, receipt=99, now_ms=8000,
        committed=True, suppressed=False,
    )
    assert refresh_preference_reaction(live, 8100, suppressed=True) is None
    print("reaction: OK")


def render_preferences_pages():
    if not BUILD.is_dir():
        raise SystemExit(f"missing {BUILD}; run make build-tdisplay")
    OUT.mkdir(parents=True, exist_ok=True)
    pet = _pet_with_learned_training()
    other = Pet(species="champion", state="live")
    other.profile = PetProfile.from_words((5, 6, 7, 8))
    other.stats.update(h=90, e=90, p=90)
    other.language = "ES"
    # other has no learned preference
    collection = Collection.from_pet(pet, other)
    with tempfile.TemporaryDirectory(prefix="vpet-life-pref-") as temporary:
        services = SimulatorServices(temporary)
        services.collection = collection
        session = CollectionSession(pet, services)
        session.page = "preferences"
        session.target = 0
        image = render_collection(BUILD, session)
        path_learned = OUT / "preferences-learned-es.png"
        image.save(path_learned)
        # Capture label pixels roughly: cyan text region should differ from muted ---
        session.target = 1
        image_b = render_collection(BUILD, session)
        path_other = OUT / "preferences-other-es.png"
        image_b.save(path_other)
        # Read-only: encode unchanged
        before = collection.encode()
        session.target = 0
        render_collection(BUILD, session)
        session.target = 1
        render_collection(BUILD, session)
        session.target = 0
        render_collection(BUILD, session)
        assert collection.encode() == before
    print(f"render: OK -> {path_learned.name}, {path_other.name}")
    return path_learned, path_other


def main():
    check_labels()
    check_reaction_via_training()
    learned_png, other_png = render_preferences_pages()
    print("VALIDATE_LIFE_PREF_SIM OK")
    print(learned_png)
    print(other_png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
