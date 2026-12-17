#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <LittleFS.h>
#include "vpet/BatteryGauge.h"
#include "vpet/Renderer.h"

int main(int argc, char** argv) {
    if (argc == 1) {
        vpet::BatteryGauge gauge;
        assert(gauge.level() == -1);
        for (int mv : {3000, 3400, 3500, 3700, 3750, 3950, 4000, 4200, 4350}) {
            vpet::BatteryGauge fresh;
            fresh.sample(mv, true);
            assert(fresh.level() == (mv >= 4000 ? 3 : mv >= 3750 ? 2 : mv >= 3500 ? 1 : 0));
        }
        for (int mv : {0, 2999, 4351, 6000}) {
            gauge.sample(4200, true);
            gauge.sample(mv, true);
            assert(gauge.level() == -1 && gauge.millivolts() == 0);
        }
        gauge.sample(4200, false);
        assert(gauge.level() == -1);
        gauge.sample(3750, true);
        for (int n = 0; n < 100; ++n) gauge.sample(n % 2 ? 3720 : 3780, true);
        assert(gauge.level() == 2);
        for (int n = 0; n < 40; ++n) gauge.sample(3300, true);
        assert(gauge.level() == 0);
        for (int n = 0; n < 40; ++n) gauge.sample(4200, true);
        assert(gauge.level() == 3);
        return 0;
    }
    assert(argc == 5);
    assetRoot = argv[1];
    const int level = atoi(argv[2]);
    const std::string mode = argv[3];
    const int petX = atoi(argv[4]);
    vpet::PetState pet;
    pet.evolveTo(vpet::SpeciesId::Rookie);
    pet.setHunger(80); pet.setEnergy(80); pet.setHappiness(80);
    vpet::Motion motion(petX * 2 + 88, 135, 24, 88);
    motion.setSpecies(pet.species());
    if (mode == "sleep") { pet.sleep.asleep = true; motion.startAction(vpet::Action::Rest, 0); }
    if (mode == "dead") pet.restoreInjury(true, 15, true);
    TFT_eSPI display; TFT_eSprite canvas, scene;
    canvas.setSwapBytes(true); scene.setSwapBytes(true);
    vpet::AssetStore assets; assert(assets.begin().mounted);
    vpet::Renderer renderer(display, canvas, scene, assets);
    renderer.setBatteryLevel(level);
    renderer.draw({pet, motion, 0, 0, true, mode == "sleep" ? 1380 : 720}, mode == "panel" ? 104 : 0);
    printf("P6\n240 135\n255\n");
    for (int y = 0; y < 135; ++y) for (int x = 0; x < 240; ++x) {
        const uint16_t c = canvas.readPixel(x, y);
        const unsigned char rgb[] = {static_cast<unsigned char>((c >> 11) * 255 / 31),
            static_cast<unsigned char>(((c >> 5) & 63) * 255 / 63),
            static_cast<unsigned char>((c & 31) * 255 / 31)};
        fwrite(rgb, 1, 3, stdout);
    }
}
