#include "vpet/ContentInstallAdapter.h"

#include <LittleFS.h>
#include <mbedtls/sha256.h>

namespace vpet {
namespace {
constexpr const char* kStaging = "/staging/pack.bin";
constexpr const char* kActive = "/packages/active.json";
}

std::string ContentInstallAdapter::toHex(const uint8_t digest[32]) {
    static const char* digits = "0123456789abcdef";
    std::string out(64, '0');
    for (int i = 0; i < 32; ++i) {
        out[i * 2] = digits[digest[i] >> 4];
        out[i * 2 + 1] = digits[digest[i] & 0xf];
    }
    return out;
}

bool ContentInstallAdapter::ensureParentDirs(const char* path) {
    std::string current;
    for (const char* p = path; *p; ++p) {
        current.push_back(*p);
        if (*p == '/' && current.size() > 1) {
            std::string dir = current.substr(0, current.size() - 1);
            if (!LittleFS.exists(dir.c_str()) && !LittleFS.mkdir(dir.c_str())) return false;
        }
    }
    return true;
}

bool ContentInstallAdapter::writeAll(const char* path, const uint8_t* data, size_t size) {
    if (!ensureParentDirs(path)) return false;
    File file = LittleFS.open(path, "w");
    if (!file) return false;
    const size_t written = file.write(data, size);
    file.close();
    return written == size;
}

bool ContentInstallAdapter::sha256File(const char* path, uint32_t expectedSize, std::string& outHex) {
    File file = LittleFS.open(path, "r");
    if (!file || file.size() != expectedSize) { if (file) file.close(); return false; }
    mbedtls_sha256_context ctx;
    mbedtls_sha256_init(&ctx);
    mbedtls_sha256_starts_ret(&ctx, 0);
    uint8_t buffer[512];
    uint32_t left = expectedSize;
    while (left) {
        const size_t n = file.read(buffer, left > sizeof(buffer) ? sizeof(buffer) : left);
        if (!n) { file.close(); mbedtls_sha256_free(&ctx); return false; }
        mbedtls_sha256_update_ret(&ctx, buffer, n);
        left -= static_cast<uint32_t>(n);
    }
    file.close();
    uint8_t digest[32];
    mbedtls_sha256_finish_ret(&ctx, digest);
    mbedtls_sha256_free(&ctx);
    outHex = toHex(digest);
    return true;
}

bool ContentInstallAdapter::begin(const std::string& id, const std::string& version,
                                  uint32_t total, const std::string& sha256) {
    if (!session_.begin(id, version, total, sha256)) return false;
    LittleFS.mkdir("/staging");
    LittleFS.remove(kStaging);
    File file = LittleFS.open(kStaging, "w");
    if (!file) { session_.abort(); return false; }
    // Pre-size by writing zeros in chunks to detect space failure early.
    uint8_t zero[256]{};
    uint32_t left = total;
    while (left) {
        const size_t n = left > sizeof(zero) ? sizeof(zero) : left;
        if (file.write(zero, n) != n) {
            file.close();
            LittleFS.remove(kStaging);
            session_.abort();
            return false;
        }
        left -= static_cast<uint32_t>(n);
    }
    file.close();
    return true;
}

bool ContentInstallAdapter::writeChunk(uint32_t offset, const uint8_t* data, uint32_t size,
                                       const std::string& chunkSha) {
    uint8_t digest[32];
    mbedtls_sha256(data, size, digest, 0);
    if (toHex(digest) != chunkSha) return false;
    if (!session_.noteChunk(offset, size, chunkSha)) return false;
    File file = LittleFS.open(kStaging, "r+");
    if (!file) return false;
    if (!file.seek(offset)) { file.close(); return false; }
    const size_t written = file.write(data, size);
    file.close();
    return written == size;
}

bool ContentInstallAdapter::commit() {
    if (session_.state() != InstallState::Ready) return false;
    std::string actual;
    if (!sha256File(kStaging, session_.totalBytes(), actual) || actual != session_.expectedSha256()) {
        return false;
    }
    const std::string dest = std::string("/packages/") + session_.packageId() + "/" +
                             session_.version() + "/pack.bin";
    if (!ensureParentDirs(dest.c_str())) return false;
    LittleFS.remove(dest.c_str());
    if (!LittleFS.rename(kStaging, dest.c_str())) {
        File src = LittleFS.open(kStaging, "r");
        if (!src) return false;
        File out = LittleFS.open(dest.c_str(), "w");
        if (!out) { src.close(); return false; }
        uint8_t buffer[512];
        while (true) {
            const int n = src.read(buffer, sizeof(buffer));
            if (n <= 0) break;
            if (out.write(buffer, n) != static_cast<size_t>(n)) {
                out.close(); src.close(); LittleFS.remove(dest.c_str()); return false;
            }
        }
        out.close();
        src.close();
        LittleFS.remove(kStaging);
    }
    const std::string active = std::string("{\"id\":\"") + session_.packageId() +
                               "\",\"version\":\"" + session_.version() + "\"}\n";
    if (!writeAll(kActive, reinterpret_cast<const uint8_t*>(active.data()), active.size())) {
        return false;
    }
    return session_.markActivated();
}

bool ContentInstallAdapter::abort() {
    LittleFS.remove(kStaging);
    session_.abort();
    return true;
}

}  // namespace vpet
