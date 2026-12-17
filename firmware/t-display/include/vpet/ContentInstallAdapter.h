#pragma once

#include "vpet/ContentInstallSession.h"
#include <string>

namespace vpet {

// LittleFS staging under /staging/pack.bin; activated copy under /packages/<id>/<ver>/pack.bin.
class ContentInstallAdapter {
public:
    ContentInstallSession& session() { return session_; }
    const ContentInstallSession& session() const { return session_; }

    bool begin(const std::string& id, const std::string& version, uint32_t total, const std::string& sha256);
    bool writeChunk(uint32_t offset, const uint8_t* data, uint32_t size, const std::string& chunkSha);
    bool commit();
    bool abort();

private:
    ContentInstallSession session_;
    bool ensureParentDirs(const char* path);
    bool writeAll(const char* path, const uint8_t* data, size_t size);
    bool sha256File(const char* path, uint32_t expectedSize, std::string& outHex);
    static std::string toHex(const uint8_t digest[32]);
};

}  // namespace vpet
