#include <vpet/ContentInstallSession.h>
#include <cassert>
#include <iostream>
#include <string>

using vpet::ContentInstallSession;
using vpet::InstallState;

int main(int argc, char** argv) {
    std::string mode = argc > 1 ? argv[1] : "selftest";
    if (mode != "selftest") return 2;
    ContentInstallSession session;
    assert(session.begin("demo.line", "1.0.0", 10, std::string(64, 'a')));
    assert(session.state() == InstallState::Receiving);
    assert(session.noteChunk(0, 4, std::string(64, 'b')));
    assert(session.received() == 4);
    assert(session.noteChunk(0, 4, std::string(64, 'b')));  // duplicate
    assert(!session.noteChunk(0, 4, std::string(64, 'c')));  // conflict
    assert(!session.noteChunk(5, 1, std::string(64, 'd')));  // gap
    assert(session.noteChunk(4, 6, std::string(64, 'e')));
    assert(session.state() == InstallState::Ready);
    assert(session.markActivated());
    assert(session.state() == InstallState::Activated);
    session.abort();
    assert(session.state() == InstallState::Aborted);
    std::cout << "selftest ok\n";
    return 0;
}
