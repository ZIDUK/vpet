#pragma once
#include <cassert>
#include <cstdint>
constexpr int OUTPUT = 1, HIGH = 1, ADC_11db = 3;
inline uint32_t batteryTestNow = 0, batteryTestAdc = 2100, batteryTestReads = 0;
inline void pinMode(int pin, int mode) { assert(pin == 14 && mode == OUTPUT); }
inline void digitalWrite(int pin, int state) { assert(pin == 14 && state == HIGH); }
inline void analogReadResolution(int bits) { assert(bits == 12); }
inline void analogSetPinAttenuation(int pin, int attenuation) { assert(pin == 34 && attenuation == ADC_11db); }
inline uint32_t millis() { return batteryTestNow; }
inline uint32_t micros() { return batteryTestNow * 1000; }
inline uint32_t analogReadMilliVolts(int pin) { assert(pin == 34); ++batteryTestReads; return batteryTestAdc; }
struct BatteryTestSerial {
    template<typename... Args> void printf(const char*, Args...) {}
};
inline BatteryTestSerial Serial;
