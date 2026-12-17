#include <vpet/PreferenceReaction.h>
#include <vpet/PreferenceSummary.h>

#include <cassert>
#include <cstdint>
#include <iostream>
#include <sstream>
#include <string>

using vpet::PreferenceReaction;
using vpet::PreferenceSummary;
using vpet::kPreferenceReactionMs;
using vpet::offerPreferenceReaction;
using vpet::refreshPreferenceReaction;

int main() {
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream args(line);
        std::string op;
        args >> op;
        if (op == "offer") {
            int preferred = 0, domain = 0, context = 0, action = 0, committed = 0, suppressed = 0;
            uint64_t receipt = 0;
            uint32_t now = 0;
            int64_t currentReceipt = -1;
            uint32_t currentExpires = 0;
            args >> preferred >> domain >> context >> action >> receipt >> now >> committed >> suppressed
                 >> currentReceipt >> currentExpires;
            assert(args);
            PreferenceSummary previous;
            previous.state = PreferenceSummary::State::Learned;
            previous.action = static_cast<int8_t>(preferred);
            previous.observations = 3;
            previous.margin = 5;
            PreferenceReaction current;
            const PreferenceReaction* curPtr = nullptr;
            if (currentReceipt >= 0) {
                current.present = true;
                current.receipt = static_cast<uint64_t>(currentReceipt);
                current.expiresAt = currentExpires;
                std::strncpy(current.petId, "pet", sizeof(current.petId) - 1);
                curPtr = &current;
            }
            const auto offered = offerPreferenceReaction(
                previous, domain, context, action, "pet", receipt, now,
                committed != 0, suppressed != 0, curPtr);
            std::cout << (offered.present ? 1 : 0) << ' ' << offered.receipt << ' '
                      << offered.expiresAt << '\n';
        } else if (op == "refresh") {
            uint32_t expires = 0, now = 0;
            int suppressed = 0;
            args >> expires >> now >> suppressed;
            assert(args);
            PreferenceReaction reaction;
            reaction.present = true;
            reaction.receipt = 1;
            reaction.expiresAt = expires;
            std::strncpy(reaction.petId, "pet", sizeof(reaction.petId) - 1);
            const auto kept = refreshPreferenceReaction(reaction, now, suppressed != 0);
            std::cout << (kept.present ? 1 : 0) << '\n';
        } else if (op == "selftest") {
            assert(kPreferenceReactionMs == 1500);
            PreferenceSummary learned;
            learned.state = PreferenceSummary::State::Learned;
            learned.action = 0;
            const auto offered = offerPreferenceReaction(
                learned, 0, 0, 0, "pet", 1, 1000, true, false);
            assert(offered.present && offered.expiresAt == 2500);
            assert(refreshPreferenceReaction(offered, 2499, false).present);
            assert(!refreshPreferenceReaction(offered, 2500, false).present);
            std::cout << "selftest ok\n";
        } else {
            return 2;
        }
    }
}
