#pragma once

#include <array>
#include <cstdint>
#include <cstring>
#include <string>

namespace vpet {

// Recoverable install session matching core/content_install.py (no filesystem).
enum class InstallState : uint8_t {
    Idle = 0, Receiving = 1, Ready = 2, Activated = 3, Aborted = 4
};

inline const char* installStateName(InstallState state) {
    switch (state) {
        case InstallState::Receiving: return "receiving";
        case InstallState::Ready: return "ready";
        case InstallState::Activated: return "activated";
        case InstallState::Aborted: return "aborted";
        default: return "idle";
    }
}

class ContentInstallSession {
public:
    InstallState state() const { return state_; }
    const std::string& packageId() const { return id_; }
    const std::string& version() const { return version_; }
    uint32_t totalBytes() const { return total_; }
    uint32_t received() const { return received_; }
    const std::string& expectedSha256() const { return digest_; }

    bool begin(const std::string& id, const std::string& version, uint32_t total, const std::string& sha256) {
        if (!validId(id) || !validVersion(version) || total == 0 || total > 8u * 1024u * 1024u) return false;
        if (!validSha(sha256)) return false;
        if (state_ != InstallState::Idle && state_ != InstallState::Aborted && state_ != InstallState::Activated) {
            return false;
        }
        id_ = id; version_ = version; total_ = total; digest_ = sha256;
        received_ = 0; chunkCount_ = 0; state_ = InstallState::Receiving;
        return true;
    }

    // Records a contiguous chunk. Duplicate identical chunks are accepted.
    bool noteChunk(uint32_t offset, uint32_t size, const std::string& chunkSha) {
        if (state_ != InstallState::Receiving || size == 0 || offset + size > total_) return false;
        if (!validSha(chunkSha)) return false;
        for (uint8_t i = 0; i < chunkCount_; ++i) {
            if (chunks_[i].offset == offset) {
                return chunks_[i].size == size && chunks_[i].sha == chunkSha;
            }
        }
        if (offset > received_) return false;
        if (chunkCount_ >= chunks_.size()) return false;
        chunks_[chunkCount_++] = {offset, size, chunkSha};
        uint32_t cursor = 0;
        bool progressed = true;
        while (progressed) {
            progressed = false;
            for (uint8_t i = 0; i < chunkCount_; ++i) {
                if (chunks_[i].offset == cursor) {
                    cursor += chunks_[i].size;
                    progressed = true;
                    break;
                }
            }
        }
        received_ = cursor;
        if (received_ == total_) state_ = InstallState::Ready;
        return true;
    }

    bool markActivated() {
        if (state_ != InstallState::Ready) return false;
        state_ = InstallState::Activated;
        chunkCount_ = 0;
        return true;
    }

    void abort() {
        state_ = InstallState::Aborted;
        received_ = 0;
        chunkCount_ = 0;
    }

private:
    struct Chunk { uint32_t offset = 0, size = 0; std::string sha; };
    static bool validSha(const std::string& value) {
        if (value.size() != 64) return false;
        for (char c : value) {
            if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return false;
        }
        return true;
    }
    static bool validVersion(const std::string& value) {
        // digit+.digit+.digit+
        int dots = 0; bool digit = false;
        for (char c : value) {
            if (c == '.') { if (!digit) return false; dots++; digit = false; }
            else if (c >= '0' && c <= '9') digit = true;
            else return false;
        }
        return digit && dots == 2;
    }
    static bool validId(const std::string& value) {
        if (value.empty() || value.size() > 40) return false;
        for (char c : value) {
            if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '.' || c == '-' || c == '_')) return false;
        }
        return value[0] >= 'a' && value[0] <= 'z';
    }

    InstallState state_ = InstallState::Idle;
    std::string id_, version_, digest_;
    uint32_t total_ = 0, received_ = 0;
    std::array<Chunk, 64> chunks_{};
    uint8_t chunkCount_ = 0;
};

}  // namespace vpet
