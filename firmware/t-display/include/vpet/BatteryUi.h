#pragma once

#include <cstdint>

namespace vpet::battery_ui {

constexpr int16_t x = 213, y = 120, width = 24, height = 12;

template <typename Canvas>
void draw(Canvas& canvas, int8_t level) {
    constexpr uint16_t outline = 0x08a3, shell = 0x9d77, light = 0xc6ba;
    constexpr uint16_t cavity = 0x1105, green = 0xafe2, empty = 0x1986;
    canvas.fillRect(x + 2, y, 18, 12, outline);
    canvas.fillRect(x + 1, y + 1, 20, 10, outline);
    canvas.fillRect(x, y + 3, 24, 6, outline);
    canvas.fillRect(x + 2, y + 2, 18, 8, shell);
    canvas.fillRect(x + 3, y + 1, 16, 1, light);
    canvas.fillRect(x + 21, y + 4, 2, 4, shell);
    canvas.fillRect(x + 3, y + 3, 16, 6, cavity);
    if (level < 0) {
        canvas.fillRect(x + 8, y + 5, 6, 2, shell);
        return;
    }
    for (int8_t index = 0; index < 3; ++index)
        canvas.fillRect(x + 4 + index * 5, y + 3, 3, 6, index < level ? green : empty);
}

}  // namespace vpet::battery_ui
