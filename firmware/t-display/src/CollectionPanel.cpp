#include "vpet/CollectionPanel.h"

#include <TFT_eSPI.h>
#include <algorithm>
#include <array>
#include <cstdio>
#include <limits>
#include <memory>
#include <new>
#include "vpet/AssetStore.h"
#include "vpet/Breeding.h"
#include "vpet/OptionMenu.h"
#include "vpet/PetDefinition.h"

namespace vpet {
namespace {
breeding::Parent parent(const PetState& pet, const CollectionSlot& slot) {
    breeding::Parent p;
    p.pet_id=pet.profile.petId();
    p.sex=pet.profile.sex()==Sex::Male ? "M" : "F";
    p.line_id=slot.lineage; p.adult=pet.techniqueStage()>0;
    p.health=pet.health(); p.hunger=pet.hunger(); p.energy=pet.energy(); p.happiness=pet.happiness();
    p.injured=pet.injured(); p.dead=pet.dead(); p.asleep=pet.sleep.asleep;
    p.away=pet.exploration.away(); p.paused=pet.cold(); p.busy=pet.pendingAction()!=Action::None;
    p.cooldown_remaining=slot.cooldownMs;
    p.parents={pet.profile.parentA(),pet.profile.parentB()};
    for (size_t i=0;i<4;++i) p.grandparents[i]=slot.ancestors[i];
    return p;
}
}

CollectionPanel::CollectionPanel(CollectionStore& store, SettingsStore& legacy, ProfileGenerator profiles,
                                 SeedGenerator seeds, TFT_eSprite* canvas, AssetStore* assets, LearningRuntime* learning)
    : store_(store), legacy_(legacy), profiles_(profiles), seeds_(seeds), canvas_(canvas), assets_(assets), learning_(learning) {}

CollectionLoad CollectionPanel::load(PetState& pet, Settings& settings) {
    pendingElapsed_=0;
    const auto result=store_.load(state_);
    if (result==CollectionLoad::Missing) {
        if (failed_) return CollectionLoad::Error;
        enabled_=false; return result;
    }
    if (result!=CollectionLoad::Loaded || !store_.readPet(state_,state_.active,pet,settings)) {
        error("Almacen no disponible",true); return CollectionLoad::Error;
    }
    if (learning_ && !learning_->load(state_.slots[state_.active],store_.progressRecord())) {
        error("Politica no disponible",true); return CollectionLoad::Error;
    }
    enabled_=true; failed_=careFailed_=careUnsettled_=false; return CollectionLoad::Loaded;
}

void CollectionPanel::error(const char* message, bool storage) {
    message_=message; page_=Page::Error; cursor_=0; blockReason_=BlockReason::None;
    if (storage) failed_=true;
}
bool CollectionPanel::flush() {
    if (!pendingElapsed_) return !failed();
    if (failed()) return false;
    if (!store_.advance(state_,pendingElapsed_,false)) {
        if (store_.compactCare() && !store_.blocked()) careFailed_=true;
        else error("Error al guardar",true);
        return false;
    }
    pendingElapsed_=0; return settleCare();
}
bool CollectionPanel::save(const PetState& pet, const Settings& settings) {
    if (!enabled_ || failed() || !(learning_ && store_.progressEnabled() ?
        learning_->checkpoint(store_,state_,pet,settings,pendingElapsed_) :
        store_.saveActive(state_,pet,settings,nullptr,pendingElapsed_))) {
        error("Error al guardar",true); return false;
    }
    pendingElapsed_=0;
    return true;
}
bool CollectionPanel::saveProgress(const PetState& pet, const Settings& settings) {
    return store_.progressEnabled()?saveExperience(pet,settings,nullptr,0):save(pet,settings);
}
bool CollectionPanel::checkpoint(const PetState& pet, const Settings& settings) {
    if (!enabled_ || failed()) return false;
    const bool saved=learning_?learning_->checkpoint(store_,state_,pet,settings,pendingElapsed_):
        store_.saveActive(state_,pet,settings,nullptr,pendingElapsed_);
    if(saved) { pendingElapsed_=0; return true; }
    if(!interrupted()) error("Error al guardar",true);
    return false;
}
bool CollectionPanel::saveCare(const PetState& pet, const Settings& settings) {
    if (!store_.compactCare()) return save(pet,settings);
    if (!enabled_ || failed_ || careUnsettled_ || !store_.saveCare(state_,pet,settings,pendingElapsed_)) {
        careFailed_=true; return false;
    }
    pendingElapsed_=0; careUnsettled_=true; careFailed_=false; return true;
}
bool CollectionPanel::settleCare() {
    if (!store_.compactCare()) return !failed_;
    careUnsettled_=!store_.settleCare(); careFailed_=careUnsettled_;
    return !failed_ && !careFailed_;
}
bool CollectionPanel::recoverCare(const PetState& pet, const Settings& settings) {
    if (!store_.compactCare()) return save(pet,settings);
    if (careUnsettled_) return settleCare();
    return saveCare(pet,settings) && settleCare();
}
bool CollectionPanel::recoverRejectedSave() {
    if (!enabled_) return false;
    std::unique_ptr<CollectionState> durable(new (std::nothrow) CollectionState);
    std::unique_ptr<PetState> saved(new (std::nothrow) PetState);
    Settings settings;
    // A rejected transaction can resume only from the exact authoritative view
    // that preceded it. readPet rechecks metadata, CRC and the care receipt.
    if (!durable || !saved || store_.load(*durable)!=CollectionLoad::Loaded ||
        durable->sequence!=state_.sequence || durable->active!=state_.active ||
        !store_.readPet(state_,state_.active,*saved,settings) ||
        (learning_ && !learning_->load(state_.slots[state_.active],store_.progressRecord()))) return false;
    failed_=careFailed_=careUnsettled_=false;
    return true;
}
bool CollectionPanel::saveExperience(const PetState& pet, const Settings& settings,
                                    const RuntimeExperience* events, size_t count) {
    if (!count && !store_.progressEnabled()) return save(pet,settings);
    if (!enabled_ || failed_ || !learning_ || (!store_.progressEnabled() && !flush())) {
        saveFailure_="precondition";
        error("Error al guardar politica",true); return false;
    }
    if (!learning_->commit(store_,state_,pet,settings,events,count,store_.progressEnabled()?pendingElapsed_:0)) {
        saveFailure_=learning_->commitFailure();
        error("Error al guardar politica",true); return false;
    }
    if(store_.progressEnabled()) {
        pendingElapsed_=0;
        careUnsettled_=!store_.settleCare(); careFailed_=careUnsettled_;
    }
    saveFailure_="none";
    return true;
}
int CollectionPanel::chooseAuto(const practice::Fighter& fighter, uint8_t learnedMask) const {
    if (learning_ && enabled_ && !failed_) return learning_->chooseAuto(fighter,learnedMask);
    practice::Fighter fixed=fighter; fixed.autoSelector=nullptr; fixed.autoContext=nullptr;
    return practice::choose(fixed);
}
bool CollectionPanel::accumulate(uint32_t elapsedMs, bool paused) {
    if (!enabled_) return !failed_;
    if (failed_) return false;
    if (paused) return true;
    // Checkpoint only trusted powered-on deltas. begin/load always discard RAM
    // remainder. Normally checkpoint once per minute; pending I/O can extend
    // the unsaved interval. Reboot never grants time that was not committed.
    if (elapsedMs>std::numeric_limits<uint32_t>::max()-pendingElapsed_) {
        error("Tiempo pendiente fuera de rango",true); return false;
    }
    pendingElapsed_+=elapsedMs;
    return true;
}
bool CollectionPanel::advance(uint32_t elapsedMs, bool paused) {
    if(store_.progressEnabled()) return accumulate(elapsedMs,paused);
    if (enabled_ && !paused && elapsedMs>std::numeric_limits<uint32_t>::max()-pendingElapsed_) {
        if (!flush()) return false;
    }
    if (!accumulate(elapsedMs,paused)) return false;
    if (!enabled_ || paused) return true;
    const auto& active=state_.slots[state_.active];
    const bool hatchDue=active.form==static_cast<uint8_t>(SpeciesId::Egg) && active.incubationRequiredMs &&
        pendingElapsed_>=active.incubationRequiredMs-active.incubationMs;
    return (!hatchDue && pendingElapsed_<60000) || flush();
}
bool CollectionPanel::timedEgg() const {
    return enabled_ && state_.slots[state_.active].incubationRequiredMs!=0;
}
bool CollectionPanel::hatchReady() const {
    if (!timedEgg()) return true;
    const auto& egg=state_.slots[state_.active];
    return egg.incubationMs>=egg.incubationRequiredMs ||
        (store_.progressEnabled() && pendingElapsed_>=egg.incubationRequiredMs-egg.incubationMs);
}
void CollectionPanel::open() {
    changedActive_=false; cursor_=0; parentA_=255; blockReason_=BlockReason::None;
    page_=failed_ ? Page::Error : enabled_ ? Page::List : Page::Migration;
}
void CollectionPanel::refreshParents(const PetState& pet) {
    parentMask_=0;
    for (auto& reason:candidateReason_) reason=nullptr;
    for (uint8_t a=0;a<4;++a) for (uint8_t b=a+1;b<4;++b) {
        if (parentA_!=255 && parentA_!=a && parentA_!=b) continue;
        const uint8_t candidate=parentA_==255?a:(parentA_==a?b:a);
        const char* reason=nullptr;
        if (eligible(pet,a,b,&reason)) parentMask_|=parentA_==255 ? (1u<<a)|(1u<<b) : 1u<<candidate;
        else if (reason && !candidateReason_[candidate]) candidateReason_[candidate]=reason;
        if (failed_) return;
    }
}
void CollectionPanel::beginParents(const PetState& pet, uint8_t first) {
    page_=Page::Parents; parentA_=first; message_="";
    refreshParents(pet);
    if (failed_) return;
    cursor_=0;
    while (cursor_<4 && !state_.slots[cursor_].occupied) ++cursor_;
}
bool CollectionPanel::migrate(PetState& pet, Settings& settings) {
    std::string active, backup; bool present=false;
    if (!legacy_.exportLegacySnapshots(active,backup,present)) {
        error("Migracion bloqueada",true); return false;
    }
    // Allocate missing identities only for the explicitly confirmed candidate.
    // Both originals are retained; the durable collection is the commit marker.
    PetProfile missingActive, missingBackup;
    std::unique_ptr<PetState> old(new (std::nothrow) PetState); Settings ignored;
    if (!old) { error("Memoria no disponible",true); return false; }
    if (!CollectionStore::restore(active,*old,ignored)) { error("Activo no valido",true); return false; }
    if (!old->profile.assigned() && profiles_) missingActive=profiles_();
    if (present) {
        if (!CollectionStore::restore(backup,*old,ignored)) { error("Reserva no valida",true); return false; }
        if (!old->profile.assigned() && profiles_) missingBackup=profiles_();
    }
    // Migration confirms the live individual, including care not checkpointed
    // in legacy NVS. Originals were validated above and remain untouched.
    if (!CollectionStore::capture(pet,settings,active)) { error("Activo no valido",true); return false; }
    if (!store_.migrate(state_,active,present?&backup:nullptr,missingActive,missingBackup) ||
        !store_.readPet(state_,state_.active,pet,settings)) {
        error("Migracion bloqueada",true); return false;
    }
    if (learning_ && !learning_->load(state_.slots[state_.active])) {
        error("Politica no disponible",true); return false;
    }
    enabled_=true; changedActive_=true; pendingElapsed_=0; page_=Page::List; cursor_=0; return true;
}
bool CollectionPanel::founder(const PetState& pet, const Settings& settings) {
    if (state_.count()>=CollectionState::kSlots) { error("Cuatro plazas ocupadas"); return false; }
    if (!profiles_ || !seeds_) { error("Identidad no disponible"); return false; }
    if (!save(pet,settings)) return false;
    std::unique_ptr<PetState> egg(new (std::nothrow) PetState);
    if (!egg) { error("Memoria no disponible",true); return false; }
    egg->profile=profiles_(); egg->rollDna(seeds_());
    egg->restoreItems(0,0,0,0,0,0); egg->adoptedStock=AdoptedInventory();
    if (!store_.addFounder(state_,*egg,settings,true)) { error("Fundador no guardado",store_.blocked()); return false; }
    page_=Page::List; cursor_=0; return true;
}
bool CollectionPanel::eligible(const PetState& pet, size_t a, size_t b, const char** reason) {
    if (reason) *reason="EMPTY SLOT";
    if (a>=4 || b>=4 || a==b || !state_.slots[a].occupied || !state_.slots[b].occupied) return false;
    std::unique_ptr<PetState> loaded(new (std::nothrow) PetState); Settings ignored;
    if (!loaded) { error("Memoria no disponible",true); return false; }
    if (!store_.readPet(state_,a,*loaded,ignored)) { error("Error al leer padres",true); return false; }
    const auto first=parent(a==state_.active?pet:*loaded,state_.slots[a]);
    if (!store_.readPet(state_,b,*loaded,ignored)) { error("Error al leer padres",true); return false; }
    const auto second=parent(b==state_.active?pet:*loaded,state_.slots[b]);
    auto parentBlock=[](const breeding::Parent& p)->const char* {
        if (!p.adult) return "ADULT STAGE REQUIRED";
        if (p.dead || p.injured) return "HEALTH >=80; NO INJURY";
        if (p.health<80) return "HEALTH >=80";
        if (p.hunger<60) return "SATIETY >=60";
        if (p.energy<70) return "ENERGY >=70";
        if (p.happiness<60) return "MOOD >=60";
        if (p.asleep) return "WAKE VPET";
        if (p.away) return "RETURN FROM EXPLORE";
        if (p.paused) return "UNPAUSE VPET";
        if (p.busy) return "FINISH CURRENT ACTION";
        if (p.cooldown_remaining!=0) return "BREEDING COOLDOWN";
        return breeding::detail::valid_parent(p)?nullptr:"INVALID ID / LINE / FAMILY";
    };
    const char* blocked=parentBlock(first);
    if (!blocked) blocked=parentBlock(second);
    if (!blocked && first.pet_id==second.pet_id) blocked="CHOOSE TWO DIFFERENT VPETS";
    if (!blocked && first.sex==second.sex) blocked="DIFFERENT SEX REQUIRED";
    if (!blocked && first.line_id!=second.line_id) blocked="SAME LINE REQUIRED";
    if (!blocked && !breeding::check_pair(first,second)) blocked="CLOSE RELATIVES CANNOT BREED";
    if (reason) *reason=blocked;
    return blocked==nullptr;
}
bool CollectionPanel::breed(const PetState& pet, const Settings& settings) {
    if (state_.count()>=4) { error("Cuatro plazas ocupadas"); return false; }
    if (!eligible(pet,parentA_,selected_)) { if (!failed_) error("Padres no elegibles"); return false; }
    if (!learning_ && (state_.slots[parentA_].learningRef[0] || state_.slots[selected_].learningRef[0])) {
        error("Herencia no disponible"); return false;
    }
    if (!profiles_ || !seeds_ || state_.sequence==std::numeric_limits<uint64_t>::max()) {
        error("Identidad no disponible"); return false;
    }
    if (!save(pet,settings)) return false;
    CollectionEggTransaction tx; tx.id=state_.sequence+1; tx.seed=seeds_();
    tx.parentA=parentA_; tx.parentB=selected_;
    std::unique_ptr<PetState> loaded(new (std::nothrow) PetState); Settings ignored;
    if (!loaded) { error("Memoria no disponible",true); return false; }
    std::array<uint8_t,4> dnaA,dnaB;
    uint8_t ivSumA=0,ivSumB=0;
    if (!store_.readPet(state_,parentA_,*loaded,ignored)) { error("Error al leer padres",true); return false; }
    std::copy(loaded->dna(),loaded->dna()+4,dnaA.begin());
    for (uint8_t stat=0;stat<6;++stat) ivSumA=static_cast<uint8_t>(ivSumA+loaded->ivAt(static_cast<CombatStat>(stat)));
    if (!store_.readPet(state_,selected_,*loaded,ignored)) { error("Error al leer padres",true); return false; }
    std::copy(loaded->dna(),loaded->dna()+4,dnaB.begin());
    for (uint8_t stat=0;stat<6;++stat) ivSumB=static_cast<uint8_t>(ivSumB+loaded->ivAt(static_cast<CombatStat>(stat)));
    const auto dna=breeding::offspring_dna(dnaA,dnaB,static_cast<uint32_t>(tx.seed));
    const auto a=state_.slots[parentA_].profile(), b=state_.slots[selected_].profile();
    auto identity=profiles_();
    const auto sex=breeding::offspring_sex(a.sex()==Sex::Male?"M":"F",ivSumA,
        b.sex()==Sex::Male?"M":"F",ivSumB,static_cast<uint32_t>(tx.seed));
    if (sex.empty()) { error("ADN no disponible"); return false; }
    identity.setSex(sex=="M"?Sex::Male:Sex::Female);
    *loaded=PetState();
    const std::string profileRecord="1:"+identity.petId()+":"+
        (identity.sex()==Sex::Male?"M":"F")+":"+a.petId()+":"+b.petId();
    if (!identity.assigned() || !loaded->profile.decode(profileRecord)) { error("Identidad no disponible"); return false; }
    if (learning_) {
        std::string inheritedRef;
        if (!learning_->inherit(state_.slots[parentA_],state_.slots[selected_],loaded->profile,inheritedRef) || inheritedRef.size()>64) {
            error("Error al heredar politica",true); return false;
        }
        std::snprintf(tx.learningRef,sizeof(tx.learningRef),"%s",inheritedRef.c_str());
    }
    loaded->restoreDna(dna.data()); loaded->setSexLocus(identity.sex());
    loaded->restoreItems(0,0,0,0,0,0); loaded->adoptedStock=AdoptedInventory();
    size_t child=0;
    if (!store_.commitEgg(state_,tx,*loaded,settings,child,true)) { error("Cruce no guardado",store_.blocked()); return false; }
    page_=Page::List; cursor_=child; parentA_=255; return true;
}

bool CollectionPanel::input(InputEvent event, PetState& pet, Settings& settings, const CollectionSwitchGuard& guard) {
    changedActive_=false;
    setPreview(pet);
    if (event==InputEvent::None) return false;
    if (event==InputEvent::Back) {
        if (page_==Page::List || page_==Page::Migration || page_==Page::Error) return true;
        if (page_==Page::Parents && parentA_!=255) { beginParents(pet); return false; }
        page_=enabled_?Page::List:Page::Migration; cursor_=enabled_ && selected_<7?selected_:0; parentA_=255; return false;
    }
    if (page_==Page::Error) return event==InputEvent::Action;
    if (page_==Page::Migration) {
        if (event==InputEvent::Next) cursor_=1-cursor_;
        else if (event==InputEvent::Action) {
            if (cursor_==1) return true;
            page_=Page::ConfirmMigration; cursor_=0;
        }
        return false;
    }
    if (page_==Page::List) {
        if (event==InputEvent::Next) cursor_=(cursor_+1)%7;
        else if (event==InputEvent::Action) {
            if (cursor_==6) return true;
            selected_=cursor_; cursor_=0;
            if (selected_<4 && state_.slots[selected_].occupied) page_=Page::Detail;
            else if (selected_==5) beginParents(pet);
            else page_=Page::ConfirmFounder;
        }
        return false;
    }
    if (page_==Page::Detail) {
        const bool discardable=state_.slots[selected_].form==static_cast<uint8_t>(SpeciesId::Egg) && selected_!=state_.active;
        if (event==InputEvent::Next) cursor_=(cursor_+1)%(discardable?5:4);
        else if (event==InputEvent::Action) {
            if (cursor_==3) { page_=Page::List; cursor_=selected_; }
            else if (cursor_==1) beginParents(pet,selected_);
            else if (cursor_==2) { page_=Page::Preferences; cursor_=0; }
            else if (cursor_==4 && discardable) { page_=Page::ConfirmDiscard; cursor_=0; }
            else if (selected_!=state_.active) { page_=Page::ConfirmSwitch; cursor_=0; }
        }
        return false;
    }
    if (page_==Page::Preferences) {
        if (event==InputEvent::Action) { page_=Page::Detail; cursor_=3; }
        return false;
    }
    if (page_==Page::Parents) {
        if (event==InputEvent::Next) {
            do { cursor_=(cursor_+1)%5; } while (cursor_!=4 &&
                (!state_.slots[cursor_].occupied || cursor_==parentA_));
            selectedReason_=parentA_!=255 && cursor_<4 ? candidateReason_[cursor_] : nullptr;
        }
        else if (event==InputEvent::Action) {
            if (cursor_==4) { page_=Page::List; cursor_=0; parentA_=255; }
            else if (state_.slots[cursor_].occupied) {
                if (parentA_==255) {
                    parentA_=cursor_; selectedReason_=nullptr; refreshParents(pet);
                    do { cursor_=(cursor_+1)%5; } while (cursor_!=4 &&
                        (!state_.slots[cursor_].occupied || cursor_==parentA_));
                    selectedReason_=cursor_<4?candidateReason_[cursor_]:nullptr;
                }
                else if (eligible(pet,parentA_,cursor_)) { selected_=cursor_; page_=Page::ConfirmBreed; cursor_=0; }
                else if (!failed_) selectedReason_=candidateReason_[cursor_]?candidateReason_[cursor_] : "CHECK BREEDING REQUIREMENTS";
            }
        }
        return false;
    }
    if (event==InputEvent::Next) { cursor_=1-cursor_; return false; }
    if (event!=InputEvent::Action) return false;
    if (!cursor_) { page_=enabled_?Page::List:Page::Migration; cursor_=enabled_ && selected_<7?selected_:0; return false; }
    BlockReason blocked=BlockReason::None;
    if (guard.storageError) blocked=BlockReason::Storage;
    else if (guard.pendingJournal) blocked=BlockReason::PendingSave;
    else if (pet.sleep.asleep || guard.sleeping) blocked=BlockReason::Sleeping;
    else if (pet.cold() || guard.paused) blocked=BlockReason::Paused;
    else if (pet.exploration.away() || guard.journey) blocked=BlockReason::Exploring;
    else if (guard.training) blocked=BlockReason::Training;
    else if (pet.pendingAction()!=Action::None) blocked=BlockReason::Action;
    else if (guard.arena) blocked=BlockReason::Battle;
    if (blocked!=BlockReason::None) {
        error("Operacion bloqueada"); blockReason_=blocked; return false;
    }
    const auto confirmation=page_;
    if (confirmation==Page::ConfirmMigration) migrate(pet,settings);
    else if (confirmation==Page::ConfirmFounder) founder(pet,settings);
    else if (confirmation==Page::ConfirmBreed) breed(pet,settings);
    else if (confirmation==Page::ConfirmDiscard) {
        if (store_.discardEgg(state_,selected_,true)) { page_=Page::List; cursor_=selected_; }
        else error("Desecho no disponible",store_.blocked());
    }
    else if (confirmation==Page::ConfirmSwitch) {
        std::unique_ptr<LearningState> nextPolicy;
        if (learning_ && !learning_->readPolicy(state_.slots[selected_],nextPolicy)) {
            error("Politica no disponible",true); return false;
        }
        if (!flush() || !store_.activate(state_,selected_,pet,settings,guard,true)) {
            if (!failed_) error("Cambio no disponible",store_.blocked());
        } else {
            if (learning_) learning_->adopt(std::move(nextPolicy),pet.profile.petId(),state_.slots[state_.active].learningRef);
            changedActive_=true; page_=Page::List; cursor_=selected_;
        }
    }
    return false;
}

}  // namespace vpet
