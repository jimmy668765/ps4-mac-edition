# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise the real Mac barrier under Rosetta, never a game or user save.

The negative control extracts the old production POSIX pause/resume/handler.
Masking its signal models delayed delivery deterministically: two nonqueued
signals coalesce, the write runs before suspension, then the guest sleeps forever.
"""
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CORE = ROOT / 'vendor/core/src'

HARNESS = r'''
#include <atomic>
#include <cassert>
#include <chrono>
#include <cstring>
#include <sys/mman.h>
#include <iostream>
#include <pthread.h>
#include <signal.h>
#include <thread>
#include <unistd.h>
#include <vector>
#ifndef LEGACY
#include "common/mac_thread_barrier.h"
#endif
#define SIGSLEEP SIGVTALRM
using ThreadID = pthread_t;
@@LEGACY_FUNCTIONS@@
std::atomic<bool> entered{false}, release_mask{false}, quit{false}, ready{false};
std::atomic<unsigned long> ticks{0};
static_assert(decltype(entered)::is_always_lock_free);
void Handler(int sig) { entered=true; @@HANDLER@@ }
bool Await(const auto& predicate) {
    const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);
    while (!predicate()) { if(std::chrono::steady_clock::now()>deadline) return false; usleep(100); }
    return true;
}
const char* CheckStopped(void*) noexcept {
    const auto before=ticks.load();
    usleep(2000);
    return before==ticks.load()?nullptr:"guest was still running during commit";
}
#ifndef LEGACY
struct FakeOps {
    using Thread=int; using Port=int;
    int suspend_fail{},resume_fail{},invalid{},self{},suspends{},resumes{};
    int resume_order[4]{};
    bool IsSelf(int id) { return id==self; }
    int GetPort(int id) { return id; }
    bool Valid(int id) { return id!=invalid; }
    bool Suspend(int id) { ++suspends;return id!=suspend_fail; }
    bool Resume(int id) { resume_order[resumes++]=id;return id!=resume_fail; }
};
const char* CountCommit(void* p) noexcept { ++*static_cast<int*>(p);return nullptr; }
const char* RejectCommit(void*) noexcept { return "rejected bytes"; }
struct CodeWrite { unsigned char* code; int value; };
const char* WriteCode(void* context) noexcept {
    auto* change=static_cast<CodeWrite*>(context);
    std::memcpy(change->code+1,&change->value,sizeof(change->value));
    return nullptr;
}
void ExecutableWrites() {
    auto* code=static_cast<unsigned char*>(mmap(nullptr,16384,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANON,-1,0));
    assert(code!=MAP_FAILED);
    const unsigned char initial[]={0xb8,1,0,0,0,0xc3}; // x86 mov eax,1; ret
    std::memcpy(code,initial,sizeof(initial));
    using Function=int(*)(); auto function=reinterpret_cast<Function>(code);
    std::atomic<bool> done{false};std::atomic<int> observed{0};
    std::thread executor([&]{while(!done.load())observed=function();});
    assert(Await([&]{return observed.load()==1;}));
    pthread_t ids[]={executor.native_handle()};
    for(int i=0;i<20;i++) {
        CodeWrite change{code,i%2?1:2};
        auto result=MacThreadBarrier::Run(std::span<const pthread_t>(ids),WriteCode,&change);
        assert(!result.error && result.suspended==1 && result.resumed==1);
        assert(Await([&]{return observed.load()==change.value;}));
    }
    done=true;executor.join();munmap(code,16384);
    std::cout<<"20 executable-code edits observed by a running Rosetta worker after resume\n";
}
void FailureCases() {
    int ids[]={1,2,3}; int commits=0;
    FakeOps partial;partial.suspend_fail=2;
    auto a=MacThreadBarrier::RunWith(partial,std::span<const int>(ids),CountCommit,&commits);
    assert(a.error && !commits && a.suspended==1 && a.resumed==1 && partial.resume_order[0]==1);
    FakeOps resume;resume.resume_fail=2;
    auto b=MacThreadBarrier::RunWith(resume,std::span<const int>(ids),CountCommit,&commits);
    assert(b.error && b.committed && commits==1 && b.suspended==3 && b.resumed==2);
    assert(resume.resumes==3 && resume.resume_order[0]==3 && resume.resume_order[2]==1);
    FakeOps rejected;
    auto c=MacThreadBarrier::RunWith(rejected,std::span<const int>(ids),RejectCommit,nullptr);
    assert(c.error && !c.committed && c.suspended==3 && c.resumed==3);
    FakeOps invalid;invalid.invalid=3;
    auto d=MacThreadBarrier::RunWith(invalid,std::span<const int>(ids),CountCommit,&commits);
    assert(d.error && invalid.suspends==0 && commits==1);
    FakeOps self;self.self=1;
    auto e=MacThreadBarrier::RunWith(self,std::span<const int>(ids),CountCommit,&commits);
    assert(e.error && self.suspends==0 && commits==1);
    FakeOps empty;
    auto f=MacThreadBarrier::RunWith(empty,std::span<const int>(),CountCommit,&commits);
    assert(f.error && commits==1);
    std::cout<<"6 fail-closed and balanced-resume cases passed\n";
}
#endif
int main() {
#ifndef LEGACY
    FailureCases();
#endif
    usleep(1); // Warm the syscall before suspending workers.
    struct sigaction action{}; action.sa_handler=Handler; sigemptyset(&action.sa_mask);
    assert(sigaction(SIGSLEEP,&action,nullptr)==0);
    std::thread worker([]{
        sigset_t mask;sigemptyset(&mask);sigaddset(&mask,SIGSLEEP);
        pthread_sigmask(SIG_BLOCK,&mask,nullptr); ready=true;
        while(!release_mask.load()) ++ticks;
        pthread_sigmask(SIG_UNBLOCK,&mask,nullptr);
        while(!quit.load()) ++ticks;
    });
    assert(Await([]{return ready.load() && ticks.load()>100;}));
    const char* error=nullptr;
#ifdef LEGACY
    PauseThread(worker.native_handle());
    error=CheckStopped(nullptr);
    ResumeThread(worker.native_handle());
#else
    pthread_t ids[]={worker.native_handle()};
    auto result=MacThreadBarrier::Run(std::span<const pthread_t>(ids),CheckStopped,nullptr);
    assert(result.suspended==1 && result.resumed==1);
    error=result.error;
#endif
    release_mask=true;
#ifdef LEGACY
    assert(Await([]{return entered.load();}));
#endif
    auto previous=ticks.load();usleep(20000);
    const bool advanced=ticks.load()>previous;
    std::cout<<"quiescent_during_commit="<<(!error)<<" resumed_progress="<<advanced<<"\n";
#ifdef LEGACY
    // Rescue only this disposable test worker, not a game process.
    if(!advanced) { usleep(10000); ResumeThread(worker.native_handle()); }
#else
    for(int i=0;i<250;i++) {
        auto r=MacThreadBarrier::Run(std::span<const pthread_t>(ids),CheckStopped,nullptr);
        assert(!r.error && r.suspended==1 && r.resumed==1);
    }
    std::cout<<"250 rapid production suspend/commit/resume cycles passed\n";
#endif
    quit=true;worker.join();
#ifndef LEGACY
    ExecutableWrites();
#endif
    return error || !advanced ? 1 : 0;
}
'''


class ThreadBarrierTests(unittest.TestCase):
    def test_delayed_signal_and_production_barrier(self):
        debug = (CORE/'core/debug_state.cpp').read_text()
        signals = (CORE/'core/signals.cpp').read_text()
        bodies = []
        for name in ('PauseThread', 'ResumeThread'):
            match = re.search(r'static void '+name+r'\(ThreadID id\) \{.*?#else\n(.*?)#endif\n\}', debug, re.S)
            self.assertIsNotNone(match)
            bodies.append('static void '+name+'(ThreadID id) {\n'+match[1]+'}\n')
        body = re.search(r'case SIGSLEEP: \{(.*?)\n    \}', signals, re.S)[1].replace('break;', '')
        code = HARNESS.replace('@@LEGACY_FUNCTIONS@@',''.join(bodies)).replace('@@HANDLER@@',body)
        with tempfile.TemporaryDirectory(prefix='module-cheat-barrier-') as folder:
            cpp=pathlib.Path(folder)/'probe.cpp';cpp.write_text(code)
            for legacy in (True, False):
                exe=pathlib.Path(folder)/('legacy' if legacy else 'fixed')
                cmd=['/usr/bin/clang++','-std=c++20','-arch','x86_64','-pthread','-I'+str(CORE),str(cpp),'-o',str(exe)]
                if legacy: cmd.append('-DLEGACY=1')
                compilation=subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(compilation.returncode,0,compilation.stderr)
                result=subprocess.run([str(exe)],capture_output=True,text=True,timeout=15)
                print(('negative control: ' if legacy else 'production: ')+result.stdout.strip())
                self.assertEqual(result.returncode,1 if legacy else 0,result.stderr+result.stdout)
                if legacy:
                    self.assertIn('quiescent_during_commit=0 resumed_progress=0',result.stdout)
                else:
                    self.assertIn('quiescent_during_commit=1 resumed_progress=1',result.stdout)
        ipc=(CORE/'core/ipc/ipc.cpp').read_text()
        self.assertIn('DebugState.WithGuestThreadsSuspended',ipc)


if __name__=='__main__':
    unittest.main(verbosity=2)
