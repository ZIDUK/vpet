#include "vpet/BatteryMonitor.h"
#include <esp_adc_cal.h>

int main() {
    vpet::BatteryMonitor monitor;
    monitor.begin();
    assert(monitor.level() == -1);
    monitor.tick(249);
    assert(batteryTestReads == 0);
    for (int n = 1; n <= 8; ++n) {
        monitor.tick(n * 250);
        monitor.tick(n * 250 + 1);
        assert(batteryTestReads == unsigned(n));
        assert(monitor.level() == (n == 8 ? 3 : -1));
    }
    batteryTestAdc = 1000;
    monitor.tick(2250);
    assert(monitor.level() == -1);
    batteryTestAdc = 2100;
    for (int n = 10; n <= 17; ++n) monitor.tick(n * 250);
    assert(monitor.level() == 3);

    batteryTestNow = UINT32_MAX - 100;
    vpet::BatteryMonitor rollover;
    rollover.begin();
    const auto before = batteryTestReads;
    rollover.tick(148);
    assert(batteryTestReads == before);
    rollover.tick(149);
    assert(batteryTestReads == before + 1);

    batteryTestCalibrated = false;
    vpet::BatteryMonitor unknown;
    unknown.begin();
    unknown.tick(10000);
    assert(unknown.level() == -1 && batteryTestReads == before + 1);
}
