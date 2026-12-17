#include "vpet/BatteryMonitor.h"

#include <esp_adc_cal.h>

namespace vpet {
namespace {
constexpr uint8_t enablePin = 14;
constexpr uint8_t sensePin = 34;
}

void BatteryMonitor::begin() {
    // Original LILYGO T-Display: GPIO34 senses VBAT through a 1:2 divider.
    pinMode(enablePin, OUTPUT);
    digitalWrite(enablePin, HIGH);
    analogReadResolution(12);
    analogSetPinAttenuation(sensePin, ADC_11db);
    calibrated_ = esp_adc_cal_check_efuse(ESP_ADC_CAL_VAL_EFUSE_TP) == ESP_OK ||
                  esp_adc_cal_check_efuse(ESP_ADC_CAL_VAL_EFUSE_VREF) == ESP_OK;
    lastSampleMs_ = millis();
    Serial.printf("VPET_BATTERY calibrated=%u\n", calibrated_);
}

void BatteryMonitor::tick(uint32_t nowMs) {
    if (!calibrated_ || uint32_t(nowMs - lastSampleMs_) < 250) return;
    lastSampleMs_ = nowMs;
    const uint32_t startedUs = micros();
    const uint32_t millivolts = analogReadMilliVolts(sensePin) * 2u;
    const uint32_t elapsedUs = micros() - startedUs;
    if (elapsedUs > maxSampleUs_) maxSampleUs_ = elapsedUs;
    if (millivolts < 3000 || millivolts > 4350) {
        gauge_.sample(millivolts, calibrated_);
        sum_ = 0;
        count_ = 0;
        if (uint32_t(nowMs - lastReportMs_) >= 2000) {
            lastReportMs_ = nowMs;
            Serial.printf("VPET_BATTERY valid=0 raw_mv=%u sample_max_us=%u\n",
                          unsigned(millivolts), unsigned(maxSampleUs_));
            maxSampleUs_ = 0;
        }
        return;
    }
    sum_ += millivolts;
    if (++count_ < 8) return;
    gauge_.sample((sum_ + 4) / 8, calibrated_);
    sum_ = 0;
    count_ = 0;
    lastReportMs_ = nowMs;
    Serial.printf("VPET_BATTERY mv=%u level=%d sample_max_us=%u\n",
                  gauge_.millivolts(), gauge_.level(), unsigned(maxSampleUs_));
    maxSampleUs_ = 0;
}

}  // namespace vpet
