#pragma once

#include <stdint.h>

#include "vpet/Input.h"
#include "vpet/PetState.h"
#include "vpet/OptionMenu.h"

namespace vpet {

enum class PanelId : uint8_t {
    Home,
    Status,
    Rest,
    Feeding,
    Inventory,
    EvolutionTree,
    EvolutionDetail,
    Options,
    DateTime,
    Exploration,
    Collection,
    PetMenu,
};

struct EvolutionNode {
    SpeciesId species;
    const char* label;
    bool hidden;
};

class Navigation {
public:
    static constexpr uint8_t kOptionCount = option_menu::count;
    static constexpr uint8_t kMenuCount = 9;
    static constexpr uint8_t kInventoryCount = 7;
    static constexpr uint8_t kFeedingCount = 3;
    static constexpr uint8_t kStatusPages = 4;
    static constexpr uint8_t kRestCount = 2;
    static constexpr uint8_t kEvolutionNodeCount = 5;
    static constexpr uint8_t kPetMenuCount = 3;

    static bool evolutionNodeDark(uint8_t) { return false; }
    static uint8_t evolutionNodeStage(uint8_t index) {
        return index % kEvolutionNodeCount;
    }

    void dispatch(InputEvent event);
    void setMenuIndex(uint8_t index) { menuIndex_ = index % kMenuCount; }
    void setDiscovered(bool champion, bool ultimate);
    void setCurrentSpecies(SpeciesId species);
    void openEvolutionTree(SpeciesId currentSpecies);
    void openEvolutionTree();
    void select(SpeciesId species);
    void setPanel(PanelId panel, uint8_t index = 0) { panel_ = panel; panelIndex_ = index; evolutionDetailPage_ = 0; }
    void setPanelIndex(uint8_t index) { panelIndex_ = index; }
    void setEvolutionDetailPage(uint8_t page) { evolutionDetailPage_ = page; }
    uint8_t evolutionDetailPage() const { return evolutionDetailPage_; }
    EvolutionNode selectedEvolutionNode() const;
    bool evolutionSelectedHidden() const;

    PanelId panel() const { return panel_; }
    uint8_t menuIndex() const { return menuIndex_; }
    uint8_t panelIndex() const { return panelIndex_; }
    SpeciesId selectedSpecies() const { return selectedSpecies_; }
    uint8_t currentStage() const { return currentStage_; }

private:
    void openSelectedMenu();

    PanelId panel_ = PanelId::Home;
    uint8_t menuIndex_ = 0;
    uint8_t panelIndex_ = 0;
    uint8_t evolutionDetailPage_ = 0;
    SpeciesId selectedSpecies_ = SpeciesId::Egg;
    uint8_t currentStage_ = 0;
    bool championDiscovered_ = true;
    bool ultimateDiscovered_ = true;
};

}  // namespace vpet
