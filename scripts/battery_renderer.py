"""Code-native Home battery badge, matching BatteryUi.h RGB565 pixels."""
from PIL import ImageDraw

BOX = (213, 120, 237, 132)


def draw_battery(frame, level):
    draw = ImageDraw.Draw(frame)
    x, y, _, _ = BOX

    def rect(dx, dy, width, height, color):
        rgb = ((color >> 11) * 255 // 31,
               ((color >> 5) & 63) * 255 // 63, (color & 31) * 255 // 31)
        draw.rectangle((x + dx, y + dy, x + dx + width - 1, y + dy + height - 1), fill=rgb)

    outline, shell, light = 0x08A3, 0x9D77, 0xC6BA
    cavity, green, empty = 0x1105, 0xAFE2, 0x1986
    rect(2, 0, 18, 12, outline)
    rect(1, 1, 20, 10, outline)
    rect(0, 3, 24, 6, outline)
    rect(2, 2, 18, 8, shell)
    rect(3, 1, 16, 1, light)
    rect(21, 4, 2, 4, shell)
    rect(3, 3, 16, 6, cavity)
    if level not in (0, 1, 2, 3):
        rect(8, 5, 6, 2, shell)
    else:
        for index in range(3):
            rect(4 + index * 5, 3, 3, 6, green if index < level else empty)
