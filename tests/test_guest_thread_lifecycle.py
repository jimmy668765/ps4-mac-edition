"""Extract production exit/registry functions; exercise them with host-state stubs.

Real pthreads and the actual Mach barrier are used. Guest callbacks/native-thread
bookkeeping are synthetic: this does not execute the full emulator or game.
"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def function(text, signature):
    start = text.index(signature)
    opening = text.index('{', start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[start:opening].replace('#endif', '') + text[opening:end]


PREFIX = r'''
#include <algorithm>
#include <atomic>
#include <cassert>
#include <condition_variable>
#include <cstdio>
#include <list>
#include <mutex>
#include <thread>
#include <vector>
#include <pthread.h>
#include "common/mac_thread_barrier.h"
#define PS4_SYSV_ABI
#define ASSERT(c) assert(c)
#define ASSERT_MSG(c, ...) assert(c)
#define UNREACHABLE() abort()
using ThreadID = pthread_t;
static ThreadID ThisThreadID() { return pthread_self(); }
struct DebugStateImpl {
    std::mutex guest_threads_mutex;
    std::vector<ThreadID> guest_threads;
    bool is_guest_threads_paused = false;
    void AddCurrentThreadToGuestList();
    void RemoveCurrentThreadFromGuestList();
    MacThreadBarrier::Result WithGuestThreadsSuspended(MacThreadBarrier::Callback, void*);
} DebugState;
std::atomic<int> phase{0}, released{0};
std::atomic<unsigned long> progress{0};
static void GuestStage(int n) {
    phase.store(n);
    while (released.load() < n) progress.fetch_add(1);
}
struct NativeThread {
    void Initialize() {}
    [[noreturn]] void Exit();
};
struct PthreadCleanup { void (*routine)(void*); void* routine_arg; bool onheap; };
enum class PthreadState { Running, Dead };
struct ThreadFlags { static constexpr int NeedSuspend = 1; };
bool False(int n) { return !n; }
constexpr int TidTerminated = -1;
void* const POSIX_PTHREAD_CANCELED = reinterpret_cast<void*>(-1);
struct Pthread {
    void* specific = reinterpret_cast<void*>(1);
    bool cancelling = false, no_cancel = false, requested = false;
    std::atomic<bool> cancel_async{false}, cancel_point{false};
    void* ret = nullptr;
    int flags = 0, refcount = 1;
    PthreadState state = PthreadState::Running;
    std::atomic<int> tid{1};
    std::mutex own_lock, join_wait_mutex;
    std::condition_variable join_wait_cv;
    std::mutex* lock = &own_lock;
    NativeThread native;
    NativeThread* native_thr = &native;
    std::list<PthreadCleanup*> cleanup;
    struct { void* stackaddr_attr = nullptr; size_t stacksize_attr = 0; } attr;
    void* arg = nullptr;
    void* (*start_routine)(void*) = nullptr;
    std::string name = "lifecycle-test";
    bool ShouldCancel() const { return requested && !no_cancel; }
    bool InCritical() const { return false; }
};
thread_local Pthread* g_curthread = nullptr;
void NativeThread::Exit() { pthread_exit(g_curthread->ret); }
struct ThrState {
    std::atomic<int> active_threads{2};
    static ThrState* Instance() { static ThrState s; return &s; }
    void TryCollect(Pthread* p) { p->lock->unlock(); }
};
namespace Common { void SetCurrentThreadName(const char*) {} }
namespace Core { void InitializeTLS() {} }
void UnblockPthreadCancelSignal() {}
void _thread_cleanupspecific() { GuestStage(3); }
void (*ThreadDtors)() = [] { GuestStage(2); };
void* _runOnAnotherStack(void* arg, void* fn, void*) {
    return reinterpret_cast<void*(*)(void*)>(fn)(arg);
}
'''

SUFFIX = r'''
static void* Guest(void* arg) {
    auto mode = reinterpret_cast<uintptr_t>(arg);
    if (mode == 1) posix_pthread_exit(reinterpret_cast<void*>(42));
    if (mode >= 2) {
        g_curthread->requested = true;
        if (mode == 2) PthreadTestCancel();
        else { g_curthread->cancel_async = true; PthreadCancelInterrupt(); }
        abort();
    }
    return reinterpret_cast<void*>(42);
}
static const char* Observe(void*) noexcept {
    auto before = progress.load();
    for (unsigned i = 0; i < 100000; ++i) {
        if (progress.load() != before) return "guest callback ran during transaction";
    }
    return nullptr;
}
int main() {
    int missing = 0, stale = 0;
    for (int mode = 0; mode < 4; ++mode) {
        phase = 0; released = 0; progress = 0;
        ThrState::Instance()->active_threads = 2;
        Pthread state;
        PthreadCleanup cleanup{[](void*) { GuestStage(1); }, nullptr, false};
        state.cleanup.push_back(&cleanup);
        state.start_routine = Guest;
        state.arg = reinterpret_cast<void*>(static_cast<uintptr_t>(mode));
        pthread_t worker;
        assert(pthread_create(&worker, nullptr, RunThread, &state) == 0);
        for (int stage = 1; stage <= 3; ++stage) {
            while (phase.load() != stage) std::this_thread::yield();
            {
                std::lock_guard lock(DebugState.guest_threads_mutex);
                if (DebugState.guest_threads.size() != 1) ++missing;
            }
            const auto result = DebugState.WithGuestThreadsSuspended(Observe, nullptr);
            if (!EXPECT_LEGACY || mode != 0) {
                assert(!result.error && result.committed && result.suspended == 1 && result.resumed == 1);
            }
            released = stage;
        }
        void* value = nullptr;
        assert(pthread_join(worker, &value) == 0);
        assert(value == (mode >= 2 ? POSIX_PTHREAD_CANCELED : reinterpret_cast<void*>(42)));
        std::lock_guard lock(DebugState.guest_threads_mutex);
        if (!DebugState.guest_threads.empty()) ++stale;
        DebugState.guest_threads.clear(); // reset only the negative-control fixture
    }
    if (EXPECT_LEGACY) assert(missing == 3 && stale == 3);
    else assert(missing == 0 && stale == 0);
    printf("legacy=%d missing_callback_registrations=%d stale_exited_threads=%d; four exit paths\n",
           EXPECT_LEGACY, missing, stale);
}
'''


@unittest.skipUnless(sys.platform == 'darwin', 'Mach barrier requires macOS')
class GuestLifecycleTests(unittest.TestCase):
    def test_production_exit_lifecycle_and_legacy_negative_control(self):
        kernel = (ROOT / 'vendor/core/src/core/libraries/kernel/threads/pthread.cpp').read_text()
        debug = (ROOT / 'vendor/core/src/core/debug_state.cpp').read_text()
        exit_body = function(kernel, 'static void ExitThread()')
        run_body = function(kernel, 'static void* RunThread(void* arg)').replace('\n#endif\n', '\n', 1)
        registry = '\n'.join(function(debug, sig) for sig in (
            'void DebugStateImpl::AddCurrentThreadToGuestList()',
            'void DebugStateImpl::RemoveCurrentThreadFromGuestList()',
            'MacThreadBarrier::Result DebugStateImpl::WithGuestThreadsSuspended('))
        shared = '\n'.join(function(kernel, sig) for sig in (
            'void PS4_SYSV_ABI posix_pthread_exit(void* status)',
            'void PthreadTestCancel()', 'void PthreadCancelInterrupt() noexcept'))
        with tempfile.TemporaryDirectory() as directory:
            temp = pathlib.Path(directory)
            for legacy in (True, False):
                ex, run = exit_body, run_body
                if legacy:
                    ex = ex.replace('    DebugState.RemoveCurrentThreadFromGuestList();', '')
                    # Restore the old deregistration before any guest exit callbacks.
                    run = run.replace('    posix_pthread_exit(ret);',
                                      '    DebugState.RemoveCurrentThreadFromGuestList();\n    posix_pthread_exit(ret);')
                    # On the unpatched baseline this would otherwise deregister twice (harmless).
                source = temp / f'lifecycle-{legacy}.cpp'
                source.write_text(f'#define EXPECT_LEGACY {int(legacy)}\n' + PREFIX + registry + ex + shared + run + SUFFIX)
                binary = source.with_suffix('')
                subprocess.run(['clang++', '-std=c++20', '-arch', 'x86_64', '-pthread',
                                '-I' + str(ROOT / 'vendor/core/src'), str(source), '-o', str(binary)], check=True)
                result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                print(result.stdout.strip())


if __name__ == '__main__':
    unittest.main()
