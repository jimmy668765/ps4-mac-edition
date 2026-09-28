// SPDX-License-Identifier: GPL-2.0-or-later
#include <stdio.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char** argv) {
    const char* mode = argc > 1 ? argv[1] : "normal";
    if (!strcmp(mode, "exit7")) return 7;
    if (!strcmp(mode, "exit0")) return 0;
    if (!strcmp(mode, "hang")) { for (;;) pause(); }
    fprintf(stderr, ";#IPC_ENABLED\n");
    if (strcmp(mode, "nocaps")) fprintf(stderr, ";ENABLE_MEMORY_PATCH\n;ENABLE_EMU_CONTROL\n");
    fprintf(stderr, ";#IPC_END\n");
    fflush(stderr);
    char line[512];
    while (fgets(line, sizeof(line), stdin)) {
        if (!strcmp(line, "START\n")) {
            puts("START_ACK"); fflush(stdout);
            if (strcmp(mode, "wait")) return 0;
        }
        if (!strcmp(line, "STOP\n")) return 0;
    }
    return 0;
}
