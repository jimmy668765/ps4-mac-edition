// SPDX-License-Identifier: GPL-2.0-or-later
// Read-only source -> caller-owned NEW destination; never runs a game or copies user saves.
#include <QCoreApplication>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonObject>
#include <cstdio>
#include "managed_import.h"
int main(int argc, char** argv) {
    QCoreApplication app(argc, argv);
    if (argc != 3 || QFileInfo::exists(QString::fromLocal8Bit(argv[2]))) {
        fprintf(stderr,"Usage: import_probe SOURCE_GAME NEW_QA_DATA_ROOT\n"); return 2;
    }
    std::atomic_bool cancel{false};
    const auto result=MacEdition::ImportGame({QString::fromLocal8Bit(argv[1]),QString::fromLocal8Bit(argv[2]),{}},cancel);
    QJsonObject json{{"success",result.success},{"error",result.error},{"files",result.files},
                     {"bytes",double(result.bytes)},{"destination",result.destination},{"receipt",result.receipt}};
    printf("%s\n",QJsonDocument(json).toJson().constData());
    return result.success?0:1;
}
