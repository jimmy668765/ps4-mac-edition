// SPDX-License-Identifier: GPL-2.0-or-later
// Engineering checks only. No game process is started.
#include "common/mac_module_cheats.h"
#include <cassert>
#include <iostream>
using namespace MacModuleCheats;
int main(int argc, char** argv) {
    std::vector<unsigned char> memory(4096);
    auto target=std::make_shared<Target>(); target->base=reinterpret_cast<uintptr_t>(memory.data());
    assert(target->base>0x80000000ULL); target->sha256="fixture"; target->ranges={{0,memory.size()}};
    Json profile={{"module_sha256","fixture"},
        {"master",Json::array({{{"rva","20"},{"before","00000000"},{"on","aa00bb00"}}})},
        {"mods",Json::array({
          {{"memory",Json::array({{{"rva","21"},{"off","00"},{"on","14"}}})}},
          {{"memory",Json::array({{{"rva","64"},{"off","29"},{"on","01"}}})}}
        })}};
    memory[100]=0x29;
    auto god=Prepare(profile,0,true,target,"fixture"); assert(!Commit(god)); assert(memory[32]==0xaa && memory[33]==0x14);
    auto qi=Prepare(profile,1,true,target,"fixture"); assert(!Commit(qi)); assert(memory[33]==0x14 && memory[100]==1);
    auto off=Prepare(profile,0,false,target,"fixture"); assert(!Commit(off)); assert(memory[33]==0);
    auto repeat=Prepare(profile,1,true,target,"fixture"); assert(!Commit(repeat));
    memory[100]=0xff; auto before=memory;
    auto refused=Prepare(profile,1,false,target,"fixture"); assert(Commit(refused)); assert(memory==before);
    int rejections=0;
    auto must_reject=[&](auto action){try {action();}catch(const std::exception&){rejections++;return;}assert(false);};
    must_reject([&]{auto p=profile;p["module_sha256"]="wrong";Prepare(p,0,true,target,"other");});
    must_reject([&]{auto p=profile;p["mods"][0]["memory"][0]["rva"]="ffffffffffffffff";Prepare(p,0,true,target,"other");});
    must_reject([&]{Decode("1");});
    must_reject([&]{Hex("80000000garbage");});
    must_reject([&]{Load("/tmp","macmod:../escape:0",true);});
    must_reject([&]{auto p=profile;p["master"].push_back(p["master"][0]);Prepare(p,0,true,target,"overlap");});
    // Check-all-before-write: a later bad check must not install the valid master block.
    std::fill(memory.begin(),memory.end(),0); memory[100]=0xff;
    auto atomic=Prepare(profile,1,true,target,"atomic"); before=memory;
    assert(Commit(atomic)); assert(memory==before); assert(!*atomic.initialized);
    assert(rejections==6);
    if (argc == 2) {
        std::ifstream f(argv[1]); auto real = Json::parse(f);
        std::vector<unsigned char> image(0x4700000);
        auto t = std::make_shared<Target>();
        t->base = reinterpret_cast<uintptr_t>(image.data());
        t->sha256 = real["module_sha256"];
        t->ranges = {{0,0x3de8000},{0x3e00000,0x400000},{0x4200000,0x500000}};
        for (const auto& mod : real["mods"]) for (const auto& line : mod["memory"]) {
            auto off = Decode(line["off"]); auto rva = Hex(line["rva"]);
            InRange(*t,rva,off.size()); std::memcpy(image.data()+rva,off.data(),off.size());
        }
        for (const auto& line : real["master"]) {
            auto before = Decode(line["before"]); auto rva = Hex(line["rva"]);
            InRange(*t,rva,before.size()); std::memcpy(image.data()+rva,before.data(),before.size());
        }
        for (size_t i=0;i<real["mods"].size();i++) { auto p=Prepare(real,i,true,t,"real-profile-fixture"); assert(!Commit(p)); }
        for (size_t i=0;i<real["mods"].size();i++) { auto p=Prepare(real,i,false,t,"real-profile-fixture"); assert(!Commit(p)); }
        std::cout << "Real adapter profile: 8 enable + 8 disable transactions passed in a synthetic memory image, NOT a running game.\n";
    }
    std::cout << "12 engineering scenarios passed; high-address buffer, master ordering, on/off, idempotence, rejection and no partial writes. No gameplay test.\n";
}
