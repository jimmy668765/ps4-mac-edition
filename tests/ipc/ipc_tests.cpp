// SPDX-License-Identifier: GPL-2.0-or-later
#include <QtTest>
#include <unordered_map>
#include "common/logging/log.h"
#include "ipc/ipc_client.h"

namespace Common::Log {
std::unordered_map<std::string_view, std::shared_ptr<spdlog::logger>> ALL_LOGGERS;
}

class IpcTests : public QObject {
    Q_OBJECT
    QString core() const { return QCoreApplication::applicationDirPath() + "/fake_core"; }
private slots:
    void missingExecutableRecovers() {
        IpcClient client;
        int closed = 0;
        client.gameClosedFunc = [&] { ++closed; };
        QSignalSpy failures(&client, &IpcClient::LaunchFailed);
        client.startEmulator(QFileInfo(core() + "-missing"), {}, {}, true);
        QTRY_COMPARE_WITH_TIMEOUT(failures.count(), 1, 3000);
        QCOMPARE(closed, 1);
        client.startEmulator(QFileInfo(core()), {"exit0"}, {}, true);
        QTRY_COMPARE_WITH_TIMEOUT(closed, 2, 3000);
        QCOMPARE(failures.count(), 1);
    }
    void handshakeAndCapabilitiesReset() {
        IpcClient client;
        int started = 0, closed = 0;
        client.startGameFunc = [&] { ++started; client.startGame(); };
        client.gameClosedFunc = [&] { ++closed; };
        QSignalSpy failures(&client, &IpcClient::LaunchFailed);
        client.startEmulator(QFileInfo(core()), {"normal"});
        QTRY_COMPARE_WITH_TIMEOUT(closed, 1, 3000);
        QCOMPARE(started, 1);
        QVERIFY(client.supportedCapabilities["emu_control"]);
        client.startEmulator(QFileInfo(core()), {"nocaps"});
        QTRY_COMPARE_WITH_TIMEOUT(closed, 2, 3000);
        QCOMPARE(started, 2);
        QVERIFY(!client.supportedCapabilities["emu_control"]);
        QVERIFY(!client.supportedCapabilities["memory_patch"]);
        QCOMPARE(failures.count(), 0);
    }
    void abnormalExitReportedOnce() {
        IpcClient client;
        int closed = 0;
        client.gameClosedFunc = [&] { ++closed; };
        QSignalSpy failures(&client, &IpcClient::LaunchFailed);
        client.startEmulator(QFileInfo(core()), {"exit7"}, {}, true);
        QTRY_COMPARE_WITH_TIMEOUT(failures.count(), 1, 3000);
        QCOMPARE(closed, 1);
        QVERIFY(failures[0][0].toString().contains("7"));
    }
    void duplicateStartPreservesRunningChild() {
        IpcClient client;
        int started = 0, closed = 0;
        client.startGameFunc = [&] { ++started; client.startGame(); };
        client.gameClosedFunc = [&] { ++closed; };
        QSignalSpy failures(&client, &IpcClient::LaunchFailed);
        client.startEmulator(QFileInfo(core()), {"wait"});
        QTRY_COMPARE_WITH_TIMEOUT(started, 1, 3000);
        client.startEmulator(QFileInfo(core()), {"exit0"});
        QCOMPARE(failures.count(), 1);
        QCOMPARE(closed, 0);
        client.stopEmulator();
        QTRY_COMPARE_WITH_TIMEOUT(closed, 1, 3000);
    }
    void handshakeTimeoutStopsOnlyItsChild() {
        IpcClient client;
        int closed = 0;
        client.gameClosedFunc = [&] { ++closed; };
        QSignalSpy failures(&client, &IpcClient::LaunchFailed);
        client.startEmulator(QFileInfo(core()), {"hang"});
        const auto timers = client.findChildren<QTimer*>();
        QCOMPARE(timers.size(), 1);
        timers[0]->setInterval(40); // Accelerate the actual production timer, not a replacement.
        QTRY_COMPARE_WITH_TIMEOUT(closed, 1, 3000);
        QCOMPARE(failures.count(), 1);
    }
};
QTEST_GUILESS_MAIN(IpcTests)
#include "ipc_tests.moc"
