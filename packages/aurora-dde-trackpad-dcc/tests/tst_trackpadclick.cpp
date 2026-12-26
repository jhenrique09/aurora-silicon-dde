// SPDX-License-Identifier: GPL-3.0-or-later
// The backend against tests/fake-helper and tests/fake-pkexec.
#include "trackpadclick.h"

#include <QFile>
#include <QSignalSpy>
#include <QTemporaryDir>
#include <QTest>

class TestTrackpadClick : public QObject
{
    Q_OBJECT

private:
    QTemporaryDir *m_dir = nullptr;

    void put(const QString &name, const QString &value)
    {
        QFile file(m_dir->filePath(name));
        QVERIFY(file.open(QIODevice::WriteOnly | QIODevice::Truncate));
        file.write(value.toUtf8() + '\n');
    }

    QString get(const QString &name)
    {
        QFile file(m_dir->filePath(name));
        if (!file.open(QIODevice::ReadOnly)) {
            return {};
        }
        return QString::fromUtf8(file.readAll()).trimmed();
    }

    QStringList log(const QString &name = QStringLiteral("log"))
    {
        const QString text = get(name);
        return text.isEmpty() ? QStringList {} : text.split(QLatin1Char('\n'));
    }

    // Run until the queue is empty: one refreshed() per job.
    static bool settle(TrackpadClick &click, int jobs = 1)
    {
        QSignalSpy spy(&click, &TrackpadClick::refreshed);
        while (spy.count() < jobs) {
            if (!spy.wait(5000)) {
                return false;
            }
        }
        return true;
    }

private Q_SLOTS:
    void init()
    {
        m_dir = new QTemporaryDir;
        QVERIFY(m_dir->isValid());
        qputenv("FAKE_TRACKPAD", m_dir->path().toLocal8Bit());
    }

    void cleanup()
    {
        delete m_dir;
        m_dir = nullptr;
    }

    void nothingBeforeTheFirstRead()
    {
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        QVERIFY(!click.available());
        QVERIFY(!click.forceAvailable());
        QVERIFY(!click.busy());
        QCOMPARE(click.error(), QString());
        // Changes are refused until the helper has reported something.
        click.setLevel("firm");
        click.setForceKey("f13");
        QVERIFY(!click.busy());
        QTest::qWait(200);
        QVERIFY(log().isEmpty());
        QVERIFY(log("pkexec-log").isEmpty());
    }

    void hostControlled_data()
    {
        QTest::addColumn<QString>("level");
        QTest::addColumn<QString>("live");
        QTest::addColumn<QString>("saved");
        for (const QString &level : TrackpadClick::levels()) {
            for (const QString &live : TrackpadClick::keys()) {
                for (const QString &saved : TrackpadClick::keys()) {
                    QTest::addRow("%s-%s-%s", qPrintable(level), qPrintable(live), qPrintable(saved))
                            << level << live << saved;
                }
            }
        }
    }

    void hostControlled()
    {
        QFETCH(QString, level);
        QFETCH(QString, live);
        QFETCH(QString, saved);
        put("level", level);
        put("live", live);
        put("saved", saved);

        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        QSignalSpy state(&click, &TrackpadClick::stateChanged);
        click.refresh();
        QVERIFY(settle(click));
        QVERIFY(click.available());
        QCOMPARE(click.level(), level);
        QVERIFY(click.forceAvailable());
        QCOMPARE(click.forceLive(), live);
        QCOMPARE(click.forceSaved(), saved);
        QCOMPARE(click.reason(), QString());
        // One notification for the whole read: no half-updated state.
        QCOMPARE(state.count(), 1);
        QCOMPARE(log(), QStringList({ "-", "--force" }));
        QVERIFY(log("pkexec-log").isEmpty());

        // An unchanged state is not announced again.
        click.refresh();
        QVERIFY(settle(click));
        QCOMPARE(state.count(), 1);
    }

    void setEveryLevel()
    {
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        QCOMPARE(click.level(), QString("medium"));
        for (const QString &level : { QString("light"), QString("firm"), QString("medium") }) {
            QSignalSpy busy(&click, &TrackpadClick::busyChanged);
            click.setLevel(level);
            QVERIFY(click.busy());
            QVERIFY(settle(click));
            QVERIFY(!click.busy());
            QCOMPARE(busy.count(), 2);
            QCOMPARE(click.level(), level);
            QCOMPARE(get("level"), level);
            QCOMPARE(click.error(), QString());
            QCOMPARE(log("pkexec-log").last(),
                     QString("--disable-internal-agent %1 %2").arg(FAKE_HELPER, level));
        }
    }

    void setEveryForceKey()
    {
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        for (const QString &key : { QString("info"), QString("f13"), QString("none") }) {
            click.setForceKey(key);
            QVERIFY(settle(click));
            // Only the saved key changes: the live one waits for a reboot.
            QCOMPARE(click.forceSaved(), key);
            QCOMPARE(click.forceLive(), QString("none"));
            QCOMPARE(click.error(), QString());
            QCOMPARE(log("pkexec-log").last(),
                     QString("--disable-internal-agent %1 force-%2").arg(FAKE_HELPER, key));
        }
    }

    void changesNeedPkexec()
    {
        // The helper itself refuses an unprivileged change.
        put("root", "1");
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        click.setLevel("firm");
        QVERIFY(settle(click));
        QCOMPARE(click.level(), QString("firm"));
        QCOMPARE(click.error(), QString());
    }

    void invalidValuesNeverReachTheHelper()
    {
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        click.setLevel("loud");
        click.setLevel("--restore");
        click.setLevel("force-f13");
        click.setForceKey("f14");
        click.setForceKey("");
        QVERIFY(!click.busy());
        QTest::qWait(200);
        QVERIFY(log("pkexec-log").isEmpty());
    }

    void firmwareControlled()
    {
        put("mode", "firmware");
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        QVERIFY(!click.available());
        QVERIFY(!click.forceAvailable());
        QCOMPARE(click.reason(), QString("Firmware controls clicks"));
        QCOMPARE(click.level(), QString());
        // The Force Click key is not even asked for.
        QCOMPARE(log(), QStringList({ "-" }));

        click.setLevel("firm");
        click.setForceKey("f13");
        QVERIFY(!click.busy());
        QTest::qWait(200);
        QVERIFY(log("pkexec-log").isEmpty());
        QCOMPARE(click.error(), QString());
    }

    void noTrackpad()
    {
        put("mode", "nopad");
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        QVERIFY(!click.available());
        QCOMPARE(click.reason(), QString("No host-controlled Force Touch trackpad"));
    }

    void helperMissing()
    {
        TrackpadClick click(m_dir->filePath("no-such-helper"), FAKE_PKEXEC);
        QSignalSpy state(&click, &TrackpadClick::stateChanged);
        click.refresh();
        QVERIFY(settle(click));
        QVERIFY(!click.available());
        QVERIFY(!click.forceAvailable());
        QVERIFY(!click.reason().isEmpty());
        QCOMPARE(state.count(), 1); // only the reason
        click.setLevel("firm");
        QVERIFY(!click.busy());
    }

    void unexpectedOutput()
    {
        put("mode", "garbage");
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        QVERIFY(!click.available());
        QCOMPARE(click.reason(), QString("Unexpected helper output"));
    }

    void hangingHelper()
    {
        put("mode", "hang");
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.setReadTimeout(500);
        click.refresh();
        QVERIFY(settle(click));
        QVERIFY(!click.available());
        QCOMPARE(click.reason(), QString("helper did not finish"));
    }

    void forceKeyUnavailable_data()
    {
        QTest::addColumn<QString>("reason");
        QTest::newRow("deep clicks disabled") << "Deep clicks disabled";
        QTest::newRow("custom key") << "Custom Force Click key";
        QTest::newRow("built-in driver") << "Trackpad driver is not a live module";
        QTest::newRow("foreign modprobe file") << "Unrecognized modprobe configuration";
    }

    void forceKeyUnavailable()
    {
        QFETCH(QString, reason);
        put("force", reason);
        put("level", "light");
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        // The level stays usable; only the key is hidden.
        QVERIFY(click.available());
        QCOMPARE(click.level(), QString("light"));
        QVERIFY(!click.forceAvailable());
        QCOMPARE(click.forceSaved(), QString());
        click.setForceKey("f13");
        QVERIFY(!click.busy());
        click.setLevel("firm");
        QVERIFY(settle(click));
        QCOMPARE(click.level(), QString("firm"));
    }

    void polkitDenied_data()
    {
        QTest::addColumn<QString>("decision");
        QTest::newRow("not authorized") << "deny";
        QTest::newRow("dialog dismissed") << "dismiss";
    }

    void polkitDenied()
    {
        QFETCH(QString, decision);
        put("polkit", decision);
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));

        QSignalSpy state(&click, &TrackpadClick::stateChanged);
        click.setLevel("firm");
        QVERIFY(settle(click));
        QVERIFY(!click.busy());
        QCOMPARE(click.error(), QString("permission"));
        // Still the old value, and still shown.
        QVERIFY(click.available());
        QCOMPARE(click.level(), QString("medium"));
        QCOMPARE(get("level"), QString());
        QCOMPARE(state.count(), 0);

        click.setForceKey("f13");
        QVERIFY(settle(click));
        QCOMPARE(click.error(), QString("permission"));
        QCOMPARE(click.forceSaved(), QString("none"));

        // The message goes away when asked, and after a change that works.
        click.clearError();
        QCOMPARE(click.error(), QString());
        click.setLevel("firm");
        QVERIFY(settle(click));
        QCOMPARE(click.error(), QString("permission"));
        put("polkit", "allow");
        click.setLevel("firm");
        QVERIFY(settle(click));
        QCOMPARE(click.error(), QString());
        QCOMPARE(click.level(), QString("firm"));
    }

    void pkexecMissing()
    {
        TrackpadClick click(FAKE_HELPER, m_dir->filePath("no-such-pkexec"));
        click.refresh();
        QVERIFY(settle(click));
        click.setLevel("light");
        QVERIFY(settle(click));
        QCOMPARE(click.error(), QString("permission"));
        QCOMPARE(click.level(), QString("medium"));
        QVERIFY(!click.busy());
    }

    void helperFailsToWrite()
    {
        put("fail", "1");
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        click.setLevel("light");
        QVERIFY(settle(click));
        QCOMPARE(click.error(), QString("write"));
        QCOMPARE(click.level(), QString("medium"));
        click.setForceKey("info");
        QVERIFY(settle(click));
        QCOMPARE(click.error(), QString("write"));
        QCOMPARE(click.forceSaved(), QString("none"));
    }

    void trackpadGoesAwayDuringAChange()
    {
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        QVERIFY(click.available());
        put("mode", "firmware");
        click.setLevel("light");
        QVERIFY(settle(click));
        QVERIFY(!click.available());
        QVERIFY(!click.busy());
        QCOMPARE(click.reason(), QString("Firmware controls clicks"));
    }

    void changesRunOneAtATimeInOrder()
    {
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        QSignalSpy busy(&click, &TrackpadClick::busyChanged);
        click.setLevel("light");
        click.setForceKey("info");
        click.setLevel("firm");
        click.refresh();
        click.refresh();
        // Three changes and one read: the second refresh() is folded in.
        QVERIFY(settle(click, 4));
        QVERIFY(!click.busy());
        QCOMPARE(busy.count(), 2);
        QCOMPARE(click.level(), QString("firm"));
        QCOMPARE(click.forceSaved(), QString("info"));
        QCOMPARE(click.error(), QString());
        const QString prefix = QString("--disable-internal-agent %1 ").arg(FAKE_HELPER);
        QCOMPARE(log("pkexec-log"),
                 QStringList({ prefix + "light", prefix + "force-info", prefix + "firm" }));
        QTest::qWait(200);
        QCOMPARE(log().size(), 2 + 3 * 3 + 2);
    }

    void externalChangeIsPickedUp()
    {
        TrackpadClick click(FAKE_HELPER, FAKE_PKEXEC);
        click.refresh();
        QVERIFY(settle(click));
        put("level", "firm");
        put("saved", "f13");
        QSignalSpy state(&click, &TrackpadClick::stateChanged);
        click.refresh();
        QVERIFY(settle(click));
        QCOMPARE(state.count(), 1);
        QCOMPARE(click.level(), QString("firm"));
        QCOMPARE(click.forceLive(), QString("none"));
        QCOMPARE(click.forceSaved(), QString("f13"));
    }

    void destroyedWhileRunning()
    {
        put("mode", "hang");
        auto *click = new TrackpadClick(FAKE_HELPER, FAKE_PKEXEC);
        click->refresh();
        QTest::qWait(200);
        QTest::ignoreMessage(QtWarningMsg, "QProcess: Destroyed while process (\"" FAKE_HELPER "\") is still running.");
        delete click;
    }
};

QTEST_GUILESS_MAIN(TestTrackpadClick)
#include "tst_trackpadclick.moc"
