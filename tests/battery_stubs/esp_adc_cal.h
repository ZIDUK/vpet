#pragma once
constexpr int ESP_ADC_CAL_VAL_EFUSE_TP = 1, ESP_ADC_CAL_VAL_EFUSE_VREF = 2, ESP_OK = 0;
inline bool batteryTestCalibrated = true;
inline int esp_adc_cal_check_efuse(int) { return batteryTestCalibrated ? ESP_OK : -1; }
