#pragma once

#include "vpet/Learning.h"

#include <cstddef>
#include <cstdint>

namespace vpet {

// Read-only preference summary matching core/preference_summary.py.
// Learned only when >=2 actions have count>=3 and top mean+bias beats second
// by >=5. Bias without observations is never learned. No IO or mutation.
struct PreferenceSummary {
    enum class State : uint8_t { Learned = 0, Undetermined = 1, Unavailable = 2 };
    State state = State::Undetermined;
    int8_t action = -1;  // set only when Learned
    uint16_t observations = 0;
    int16_t margin = 0;
};

inline const char* preferenceStateName(PreferenceSummary::State state) {
    switch (state) {
        case PreferenceSummary::State::Learned: return "learned";
        case PreferenceSummary::State::Unavailable: return "unavailable";
        default: return "undetermined";
    }
}

inline PreferenceSummary summarizePreference(const LearningState* learning, int domain, int context) {
    PreferenceSummary out;
    if (learning == nullptr) {
        out.state = PreferenceSummary::State::Unavailable;
        return out;
    }
    if (domain < 0 || domain > 2 || context < 0 || context > 31) return out;

    static constexpr int kMinEligible = 2;
    static constexpr int kMinObs = 3;
    static constexpr int kMinMargin = 5;

    struct Candidate {
        int score = 0;
        int action = 0;
        uint16_t count = 0;
    };
    Candidate eligible[LearningState::ACTIONS];
    int n = 0;
    for (int action = 0; action < static_cast<int>(LearningState::ACTIONS); ++action) {
        const auto cell = learning->estimate(domain, context, action);
        if (cell.count < kMinObs) continue;
        eligible[n++] = {static_cast<int>(cell.mean) + static_cast<int>(cell.bias), action, cell.count};
    }
    if (n < kMinEligible) {
        uint16_t best_count = 0;
        for (int i = 0; i < n; ++i) {
            if (eligible[i].count > best_count) best_count = eligible[i].count;
        }
        out.observations = best_count;
        return out;
    }

    int best = 0;
    for (int i = 1; i < n; ++i) {
        if (eligible[i].score > eligible[best].score ||
            (eligible[i].score == eligible[best].score && eligible[i].action < eligible[best].action)) {
            best = i;
        }
    }
    int second = best == 0 ? 1 : 0;
    for (int i = 0; i < n; ++i) {
        if (i == best) continue;
        if (eligible[i].score > eligible[second].score ||
            (eligible[i].score == eligible[second].score && eligible[i].action < eligible[second].action)) {
            second = i;
        }
    }
    const int margin = eligible[best].score - eligible[second].score;
    out.observations = eligible[best].count;
    out.margin = static_cast<int16_t>(margin);
    if (margin >= kMinMargin) {
        out.state = PreferenceSummary::State::Learned;
        out.action = static_cast<int8_t>(eligible[best].action);
    }
    return out;
}

inline PreferenceSummary summarizePreference(const LearningState& learning, int domain, int context) {
    return summarizePreference(&learning, domain, context);
}

inline const char* preferenceDisplayLabel(const PreferenceSummary& summary,
                                          const char* const* labels, size_t count,
                                          const char* undetermined = "---",
                                          const char* unavailable = "N/A") {
    if (summary.state == PreferenceSummary::State::Unavailable) return unavailable;
    if (summary.state == PreferenceSummary::State::Learned && summary.action >= 0 &&
        static_cast<size_t>(summary.action) < count && labels && labels[summary.action]) {
        return labels[summary.action];
    }
    return undetermined;
}

}  // namespace vpet
