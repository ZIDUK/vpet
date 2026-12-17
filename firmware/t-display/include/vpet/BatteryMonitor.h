#pragma once

#include <Arduino.h>
#include "vpet/BatteryGauge.h"

namespace vpet {

class BatteryMonitor {
public:
    void begin();
    void tick(uint32_t nowMs);
    int8_t level() const { return gauge_.level(); }

private:
    BatteryGauge gauge_;
    uint32_t lastSampleMs_ = 0;
    uint32_t sum_ = 0;
    uint32_t maxSampleUs_ = 0;
    uint32_t lastReportMs_ = 0;
    uint8_t count_ = 0;
    bool calibrated_ = false;
};

}  // namespace vpet
