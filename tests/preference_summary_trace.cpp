#include <vpet/Learning.h>
#include <vpet/PreferenceSummary.h>

#include <cassert>
#include <iostream>
#include <sstream>
#include <string>

using vpet::LearningState;
using vpet::PreferenceSummary;
using vpet::preferenceStateName;
using vpet::summarizePreference;

static void selftest() {
    LearningState state;
    assert(state.record(1, 0, 0, 0, 20));
    assert(state.record(2, 0, 0, 0, 20));
    assert(state.record(3, 0, 0, 0, 20));
    assert(state.record(4, 0, 0, 1, 15));
    assert(state.record(5, 0, 0, 1, 15));
    assert(state.record(6, 0, 0, 1, 15));
    const auto learned = summarizePreference(state, 0, 0);
    assert(learned.state == PreferenceSummary::State::Learned);
    assert(learned.action == 0);
    assert(learned.observations == 3);
    assert(learned.margin == 5);

    LearningState tight;
    assert(tight.record(1, 0, 0, 0, 20));
    assert(tight.record(2, 0, 0, 0, 20));
    assert(tight.record(3, 0, 0, 0, 20));
    assert(tight.record(4, 0, 0, 1, 16));
    assert(tight.record(5, 0, 0, 1, 16));
    assert(tight.record(6, 0, 0, 1, 16));
    assert(summarizePreference(tight, 0, 0).state == PreferenceSummary::State::Undetermined);

    assert(summarizePreference(nullptr, 0, 0).state == PreferenceSummary::State::Unavailable);
    assert(summarizePreference(LearningState{}, 0, 0).state == PreferenceSummary::State::Undetermined);
    std::cout << "selftest ok\n";
}

int main() {
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream args(line);
        std::string op;
        args >> op;
        if (op == "selftest") {
            selftest();
        } else if (op == "summarize") {
            std::string wire;
            int domain = 0, context = 0;
            args >> wire >> domain >> context;
            assert(args);
            LearningState state;
            assert(state.decode(wire));
            const auto summary = summarizePreference(state, domain, context);
            std::cout << preferenceStateName(summary.state) << ' '
                      << static_cast<int>(summary.action) << ' '
                      << summary.observations << ' '
                      << summary.margin << '\n';
        } else {
            return 2;
        }
    }
}
