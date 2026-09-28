// SPDX-License-Identifier: GPL-2.0-or-later
#include <QtTest>
#include <QFile>
#include <QDirIterator>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLockFile>
#include <QTemporaryDir>
#include <QtEndian>
#include <sys/stat.h>
#include "managed_import.h"
#include "compatibility.h"
#include "import_dialog.h"
#include <QPushButton>
#include <QProgressBar>
#include <QTimer>

using namespace MacEdition;
namespace {
void Put(const QString& path, QByteArray data) {
    QDir().mkpath(QFileInfo(path).absolutePath());
    QFile f(path); if (!f.open(QIODevice::WriteOnly) || f.write(data) != data.size()) qFatal("fixture write failed");
}
QByteArray Sfo(QByteArray id = "CUSA12345", QByteArray category = "gd") {
    QByteArray keys("TITLE_ID\0CATEGORY\0", 18);
    QByteArray data = id + '\0' + category + '\0';
    QByteArray b(52, '\0'); b.replace(0, 4, QByteArray("\0PSF", 4));
    auto u32 = [&](int at, quint32 v) { qToLittleEndian(v, b.data() + at); };
    auto u16 = [&](int at, quint16 v) { qToLittleEndian(v, b.data() + at); };
    u32(4, 0x101); u32(8, 52); u32(12, 52 + keys.size()); u32(16, 2);
    u16(20, 0); u16(22, 0x204); u32(24,id.size()+1);u32(28,id.size()+1);u32(32,0);
    u16(36, 9); u16(38, 0x204); u32(40,category.size()+1);u32(44,category.size()+1);u32(48,id.size()+1);
    return b + keys + data;
}
struct Fixture {
    QTemporaryDir dir;
    QString source = dir.path() + "/原文件 (空格)/游戏";
    QString root = dir.path() + "/独立 数据";
    std::atomic_bool cancel{false};
    Fixture() {
        Put(source + "/eboot.bin", QByteArray(2 * 1024 * 1024 + 9, 'E'));
        Put(source + "/sce_sys/param.sfo", Sfo());
        Put(source + "/Media/字形 (中文).dat", QByteArray("test bytes\0binary", 17));
        QDir().mkpath(source + "/empty");
    }
    ImportResult run(ImportNotify notify = {}) { return ImportGame({source, root, {}}, cancel, notify); }
    bool jobsEmpty() const {
        return QDir(root + "/.imports").entryList({"job-*"}, QDir::Dirs | QDir::NoDotAndDotDot).isEmpty();
    }
};
}
class ImportTests : public QObject {
    Q_OBJECT
private slots:
    void happyPathAndIndependentCopy() {
        Fixture f;
        const auto before = FileDigest(f.source + "/eboot.bin");
        QList<ImportPhase> phases;
        auto r=f.run([&](const ImportProgress& p){phases.append(p.phase);});
        QVERIFY2(r.success,qPrintable(r.error)); QCOMPARE(r.files,3);
        QCOMPARE(FileDigest(f.source+"/eboot.bin"),before);
        QCOMPARE(FileDigest(r.destination+"/eboot.bin"),before);
        QVERIFY(QFileInfo(r.destination+"/empty").isDir());
        QVERIFY(QFileInfo(r.receipt).isFile());
        QVERIFY(phases.contains(ImportPhase::Verifying)); QVERIFY(f.jobsEmpty());
        Put(f.source+"/eboot.bin","changed source");
        QCOMPARE(FileDigest(r.destination+"/eboot.bin"),before);
        QVERIFY(QDir(f.source).removeRecursively());
        QCOMPARE(FileDigest(r.destination+"/eboot.bin"),before);
    }
    void duplicateNeverOverwrites() {
        Fixture f; auto first=f.run(); QVERIFY(first.success);
        const auto hash=FileDigest(first.destination+"/eboot.bin");
        Put(f.source+"/eboot.bin","another version");
        auto second=f.run(); QVERIFY(!second.success);
        QVERIFY(second.error.contains("已存在"));
        QCOMPARE(FileDigest(first.destination+"/eboot.bin"),hash); QVERIFY(f.jobsEmpty());
    }
    void cancelBeforeScan() {
        Fixture f;f.cancel=true;auto r=f.run();QVERIFY(r.cancelled);QVERIFY(!QFileInfo::exists(f.root));
    }
    void cancelMidCopy() {
        Fixture f;const auto hash=FileDigest(f.source+"/eboot.bin");
        auto r=f.run([&](const ImportProgress& p){ if(p.phase==ImportPhase::Copying && p.completed>0)f.cancel=true;});
        QVERIFY(r.cancelled);QVERIFY(!QFileInfo::exists(f.root+"/Games/CUSA12345"));QVERIFY(f.jobsEmpty());
        QCOMPARE(FileDigest(f.source+"/eboot.bin"),hash);
    }
    void cancelDuringVerification() {
        Fixture f;auto r=f.run([&](const ImportProgress& p){if(p.phase==ImportPhase::Verifying)f.cancel=true;});
        QVERIFY(r.cancelled);QVERIFY(f.jobsEmpty());QVERIFY(!QFileInfo::exists(f.root+"/Games/CUSA12345"));
    }
    void cancelBeforePublish() {
        Fixture f;auto r=f.run([&](const ImportProgress& p){if(p.phase==ImportPhase::Publishing)f.cancel=true;});
        QVERIFY(r.cancelled);QVERIFY(f.jobsEmpty());QVERIFY(!QFileInfo::exists(f.root+"/Games/CUSA12345"));
    }
    void lowDiskSpace() {
        Fixture f;auto r=ImportGame({f.source,f.root,[](const QString&){return qint64(0);}},f.cancel);
        QVERIFY(!r.success);QVERIFY(r.error.contains("空间不足"));QVERIFY(f.jobsEmpty());
    }
    void fileReplacedWithFifoDoesNotBlockCancellation() {
        Fixture f;
        auto r=ImportGame({f.source,f.root,[&](const QString&){
            QFile::remove(f.source+"/eboot.bin");
            if(::mkfifo(QFile::encodeName(f.source+"/eboot.bin").constData(),0600)!=0)qFatal("fixture fifo failed");
            return qint64(1024)*1024*1024;
        }},f.cancel);
        QVERIFY(!r.success);QVERIFY(r.error.contains("特殊文件"));QVERIFY(f.jobsEmpty());
    }
    void symlinkRejected() {
        Fixture f;Put(f.dir.path()+"/outside","do not touch");
        QVERIFY(QFile::link(f.dir.path()+"/outside",f.source+"/linked"));
        auto r=f.run();QVERIFY(!r.success);QVERIFY(r.error.contains("符号链接"));QVERIFY(f.jobsEmpty());
        QCOMPARE(FileDigest(f.dir.path()+"/outside"),QCryptographicHash::hash("do not touch",QCryptographicHash::Sha256).toHex());
    }
    void specialFileRejected() {
        Fixture f;QVERIFY(::mkfifo(QFile::encodeName(f.source+"/fifo").constData(),0600)==0);
        auto r=f.run();QVERIFY(!r.success);QVERIFY(r.error.contains("特殊文件"));
    }
    void malformedMetadataAndUnsafeId_data() {
        QTest::addColumn<QByteArray>("sfo");
        QTest::newRow("truncated")<<QByteArray("fake");
        QTest::newRow("traversal-id")<<Sfo("../escape");
        QTest::newRow("patch-not-base")<<Sfo("CUSA12345","gp");
        auto b=Sfo();qToLittleEndian(quint32(0xffffffff),b.data()+32);QTest::newRow("offset-overflow")<<b;
    }
    void malformedMetadataAndUnsafeId() {
        QFETCH(QByteArray,sfo);Fixture f;Put(f.source+"/sce_sys/param.sfo",sfo);
        auto r=f.run();QVERIFY(!r.success);QVERIFY(f.jobsEmpty());
    }
    void sourceContainsDestination() {
        Fixture f;auto r=ImportGame({f.source,f.source+"/nested/data",{}},f.cancel);
        QVERIFY(!r.success);QVERIFY(!QFileInfo::exists(f.source+"/nested"));
    }
    void aliasedAncestorCannotCreateInsideSource() {
        Fixture f;QVERIFY(QFile::link(f.source,f.dir.path()+"/alias"));
        auto r=ImportGame({f.source,f.dir.path()+"/alias/new/data",{}},f.cancel);
        QVERIFY(!r.success);QVERIFY(!QFileInfo::exists(f.source+"/new"));
    }
    void symlinkedDestinationRejected() {
        Fixture f;QDir().mkpath(f.root);QDir().mkpath(f.dir.path()+"/outside");
        QVERIFY(QFile::link(f.dir.path()+"/outside",f.root+"/Games"));
        auto r=f.run();QVERIFY(!r.success);QVERIFY(QDir(f.dir.path()+"/outside").isEmpty());
    }
    void alreadyManaged() {
        Fixture f;auto r=f.run();QVERIFY(r.success);
        auto again=ImportGame({r.destination,f.root,{}},f.cancel);QVERIFY(!again.success);
        QVERIFY(again.error.contains("无需再次导入"));
    }
    void mutationDuringCopyRollsBack() {
        Fixture f;bool mutated=false;
        auto r=f.run([&](const ImportProgress& p){if(!mutated && p.phase==ImportPhase::Copying && p.file=="eboot.bin" && p.completed>0){mutated=true;Put(f.source+"/eboot.bin","shortened");}});
        QVERIFY(mutated);QVERIFY(!r.success);QVERIFY(f.jobsEmpty());QVERIFY(!QFileInfo::exists(f.root+"/Games/CUSA12345"));
    }
    void corruptCopyRejected() {
        Fixture f;bool corrupted=false;
        auto r=f.run([&](const ImportProgress& p){if(!corrupted && p.phase==ImportPhase::Verifying){
            QDirIterator it(f.root+"/.imports",{"eboot.bin"},QDir::Files,QDirIterator::Subdirectories);
            if(it.hasNext()){Put(it.next(),"broken copied bytes");corrupted=true;}
        }});
        QVERIFY(corrupted);QVERIFY(!r.success);QVERIFY(f.jobsEmpty());QVERIFY(!QFileInfo::exists(f.root+"/Games/CUSA12345"));
    }
    void concurrentDestinationNotClobbered() {
        Fixture f;bool created=false;
        auto r=f.run([&](const ImportProgress& p){if(p.phase==ImportPhase::Publishing){
            Put(f.root+"/Games/CUSA12345/keep","existing");created=true;
        }});
        QVERIFY(created);QVERIFY(!r.success);QVERIFY(f.jobsEmpty());
        QVERIFY(QFileInfo::exists(f.root+"/Games/CUSA12345/keep"));
        QVERIFY(!QFileInfo::exists(f.root+"/Games/CUSA12345/eboot.bin"));
    }
    void replacedLibraryNeverRedirectsPublication() {
        Fixture f;const auto outside=f.dir.path()+"/outside";QDir().mkpath(outside);
        auto r=f.run([&](const ImportProgress& p){if(p.phase==ImportPhase::Publishing){
            QVERIFY(QDir().rename(f.root+"/Games",f.root+"/original-library"));
            QVERIFY(QFile::link(outside,f.root+"/Games"));
        }});
        QVERIFY(!r.success);QVERIFY(r.error.contains("移动或替换"));
        QVERIFY(QDir(outside).isEmpty());QVERIFY(f.jobsEmpty());
    }
    void importLock() {
        Fixture f;QDir().mkpath(f.root+"/.imports");QLockFile lock(f.root+"/.imports/import.lock");QVERIFY(lock.tryLock());
        auto r=f.run();QVERIFY(!r.success);QVERIFY(r.error.contains("另一个导入"));
    }
    void staleOwnedJobRecoveryPreservesUnknownDirectories() {
        Fixture f;Put(f.root+"/.imports/job-old/owner.json","{\"schema\":\"PS4MacEditionImportJob/1\"}");
        Put(f.root+"/.imports/job-old/payload/partial","partial");
        Put(f.dir.path()+"/outside-recovery/keep","retained");
        QVERIFY(QFile::link(f.dir.path()+"/outside-recovery",f.root+"/.imports/job-old/link"));
        Put(f.root+"/.imports/job-unknown/keep","unowned");
        auto r=f.run();QVERIFY2(r.success,qPrintable(r.error));
        QVERIFY(!QFileInfo::exists(f.root+"/.imports/job-old"));
        QVERIFY(QFileInfo::exists(f.dir.path()+"/outside-recovery/keep"));
        QVERIFY(QFileInfo::exists(f.root+"/.imports/job-unknown/keep"));
    }
    void sameFolderNameDifferentTitleIds() {
        Fixture f;auto a=f.run();QVERIFY(a.success);
        Put(f.source+"/sce_sys/param.sfo",Sfo("CUSA54321"));auto b=f.run();QVERIFY(b.success);
        QVERIFY(a.destination!=b.destination);QVERIFY(QFileInfo::exists(a.destination+"/eboot.bin"));
    }
    void dialogCompletesWithWorkerAndProgress() {
        Fixture f;ImportDialog dialog({f.source,f.root,{}});
        bool responsive=false;
        QTimer::singleShot(0,&dialog,[&]{responsive=true;});
        QCOMPARE(dialog.exec(),int(QDialog::Accepted));
        QVERIFY(responsive);QVERIFY2(dialog.result().success,qPrintable(dialog.result().error));
        QVERIFY(dialog.findChild<QProgressBar*>("importProgress"));QVERIFY(f.jobsEmpty());
    }
    void dialogCancelWaitsForCleanup() {
        Fixture f;ImportDialog dialog({f.source,f.root,{}});
        QTimer::singleShot(0,&dialog,[&]{
            auto button=dialog.findChild<QPushButton*>("cancelImport");QVERIFY(button);
            button->click();QVERIFY(!button->isEnabled());
        });
        dialog.exec();QVERIFY(dialog.result().cancelled);QVERIFY(f.jobsEmpty());
        QVERIFY(!QFileInfo::exists(f.root+"/Games/CUSA12345"));
    }
    void compatibilityRequiresBothFingerprints() {
        QTemporaryDir t;auto game=t.path()+"/eboot.bin";auto module=t.path()+"/Media/Modules/Il2cppUserAssemblies.prx";
        Put(game,"synthetic executable");Put(module,"synthetic module");
        SampleFingerprint fp{FileDigest(game),FileDigest(module)};
        QVERIFY(MatchesSample(game,fp));
        QProcessEnvironment env;ApplyGameCompatibility(env,{"--game",game},fp);
        QCOMPARE(env.value("SHADPS4_MAC_SPLIT_AVX_STORES"),"1");
        Put(module,"different module");
        QVERIFY(FileDigest(game)==fp.eboot); // The old eboot-only predicate incorrectly accepted this.
        QVERIFY(!MatchesSample(game,fp));ApplyGameCompatibility(env,{"--game",game},fp);
        QVERIFY(!env.contains("SHADPS4_MAC_SPLIT_AVX_STORES"));
        QFile::remove(module);QVERIFY(!MatchesSample(game,fp));
        Put(module,"synthetic module");Put(game,"different executable");QVERIFY(!MatchesSample(game,fp));
    }
    void compatibilityRemovesInheritedFlagsForUnknownArguments() {
        for(const QStringList& args : {QStringList{},QStringList{"--game"},QStringList{"-g","/missing"}}) {
            QProcessEnvironment env;env.insert("SHADPS4_MAC_SPLIT_AVX_STORES","1");ApplyGameCompatibility(env,args);
            QVERIFY(!env.contains("SHADPS4_MAC_SPLIT_AVX_STORES"));
        }
    }
};
QTEST_MAIN(ImportTests)
#include "import_tests.moc"
