#pragma once

#include <cstdint>

namespace vpet {

// Voltage bands are an estimate for a single Li-ion cell, not a fuel gauge.
class BatteryGauge {
public:
    void sample(uint32_t millivolts, bool calibrated) {
        if (!calibrated || millivolts < 3000 || millivolts > 4350) {
            level_ = -1;
            filtered_ = 0;
            return;
        }
        filtered_ = filtered_ ? (3 * filtered_ + millivolts + 2) / 4 : millivolts;
        constexpr uint16_t thresholds[] = {3500, 3750, 4000};
        if (level_ < 0) {
            level_ = 0;
            while (level_ < 3 && filtered_ >= thresholds[level_]) ++level_;
        } else {
            while (level_ < 3 && filtered_ >= thresholds[level_] + 50u) ++level_;
            while (level_ > 0 && filtered_ < thresholds[level_ - 1] - 50u) --level_;
        }
    }
    int8_t level() const { return level_; }
    uint16_t millivolts() const { return static_cast<uint16_t>(filtered_); }

private:
    int8_t level_ = -1;
    uint32_t filtered_ = 0;
};

}  // namespace vpet
