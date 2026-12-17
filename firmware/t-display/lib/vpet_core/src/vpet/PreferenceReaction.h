#pragma once

#include "vpet/PreferenceSummary.h"

#include <cstdint>
#include <cstring>

namespace vpet {

// Transient preference reaction matching core/preference_reaction.py.
// Not persisted, not queued, not restored. expires_at is uint32 monotonic ms.
struct PreferenceReaction {
    char petId[33] = {};
    uint64_t receipt = 0;
    uint32_t expiresAt = 0;
    bool present = false;
};

inline constexpr uint32_t kPreferenceReactionMs = 1500;

inline bool preferenceReactionActive(uint32_t expiresAt, uint32_t nowMs) {
    return static_cast<int32_t>(nowMs - expiresAt) < 0;
}

inline PreferenceReaction refreshPreferenceReaction(const PreferenceReaction& reaction,
                                                    uint32_t nowMs, bool suppressed) {
    PreferenceReaction out;
    if (!reaction.present || suppressed || !preferenceReactionActive(reaction.expiresAt, nowMs)) {
        return out;
    }
    return reaction;
}

inline PreferenceReaction offerPreferenceReaction(
    const PreferenceSummary& previous, int /*domain*/, int context, int action,
    const char* petId, uint64_t receipt, uint32_t nowMs,
    bool committed, bool suppressed,
    const PreferenceReaction* current = nullptr,
    uint32_t durationMs = kPreferenceReactionMs) {
    if (current && current->present && current->receipt == receipt) {
        return refreshPreferenceReaction(*current, nowMs, suppressed);
    }
    PreferenceReaction out;
    if (!committed || suppressed || petId == nullptr || petId[0] == '\0') return out;
    if (previous.state != PreferenceSummary::State::Learned) return out;
    if (previous.action != action || context != 0) return out;
    std::strncpy(out.petId, petId, sizeof(out.petId) - 1);
    out.receipt = receipt;
    out.expiresAt = nowMs + durationMs;
    out.present = true;
    return out;
}

}  // namespace vpet
