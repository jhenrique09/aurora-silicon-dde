// SPDX-License-Identifier: GPL-3.0-or-later
//
// Drives the fingerprint classes of dde-control-center from standard input
// and reports what they tell the user interface on standard output.
//
// FINGER and "free" need a source tree in which the finger can be chosen
// (DCC_FINGER_CHOICE, set by CMakeLists.txt); others answer "unsupported".
//
// Commands, one per line:
//   state                 print the current state
//   enroll [FINGER]       what the "Next" button of the enroll dialog does,
//                         without or with a finger chosen
//   free                  ask which fingers can be chosen
//   stop                  what its "Cancel" button does
//   rename OLD NEW        rename a fingerprint
//   remove NAME           delete a fingerprint
//   quit

#include "operation/charamangermodel.h"
#include "operation/charamangerworker.h"
#include "operation/fingerprintauthcontroller.h"

#include <QGuiApplication>
#include <QSocketNotifier>
#include <QStringList>
#include <QTimer>

#include <iostream>
#include <string>

using namespace dccV25;

static void say(const QString &line)
{
    std::cout << line.toStdString() << std::endl;
}

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);

    CharaMangerModel model;
    CharaMangerWorker worker(&model);
    FingerprintAuthController controller(&model, &worker);

    auto state = [&](const QString &tag) {
        say(QStringLiteral("%1 finger=%2 face=%3 iris=%4 user=%5 stage=%6 thumbs=%7 title=%8")
                .arg(tag)
                .arg(model.fingerVaild())
                .arg(model.faceDriverVaild())
                .arg(model.irisDriverVaild())
                .arg(model.userName())
                .arg(int(controller.addStage()))
                .arg(model.thumbsList().join('|'))
                .arg(controller.fingerTitleTip()));
    };

    QObject::connect(&model, &CharaMangerModel::thumbsListChanged, [](const QStringList &list) {
        say("thumbs " + list.join('|'));
    });
    QObject::connect(&model, &CharaMangerModel::enrollResult, [](CharaMangerModel::EnrollResult result) {
        say(QStringLiteral("result %1").arg(int(result)));
    });
    QObject::connect(&model, &CharaMangerModel::enrollStagePass, [](int progress) {
        say(QStringLiteral("pass %1").arg(progress));
    });
    QObject::connect(&model, &CharaMangerModel::enrollCompleted, [] { say("completed"); });
    QObject::connect(&model, &CharaMangerModel::enrollFailed, [](const QString &title, const QString &msg) {
        say("failed " + title + "|" + msg);
    });
    QObject::connect(&model, &CharaMangerModel::enrollRetry, [](const QString &title, const QString &msg) {
        say("retry " + title + "|" + msg);
    });
    QObject::connect(&model, &CharaMangerModel::enrollDisconnected, [] { say("disconnected"); });
    QObject::connect(&controller, &AbstractBiometricController::addStageChanged, [&] {
        say(QStringLiteral("stage %1").arg(int(controller.addStage())));
    });

#ifdef DCC_FINGER_CHOICE
    QObject::connect(&model, &CharaMangerModel::freeFingersChanged, [&] {
        say(QStringLiteral("fingers choice=%1 free=%2")
                .arg(int(model.fingerChoice()))
                .arg(model.freeFingers().join('|')));
    });
#endif

#ifdef DCC_THUMB_FINGERS
    QObject::connect(&model, &CharaMangerModel::thumbFingersChanged, [&] {
        QStringList names;
        const QVariantMap fingers = model.thumbFingers();
        for (auto it = fingers.cbegin(); it != fingers.cend(); ++it)
            names << it.key() + "=" + it.value().toString();
        say("where " + names.join('|'));
    });
#endif

#ifdef DCC_MAX_FINGERS
    QObject::connect(&model, &CharaMangerModel::maxFingersChanged, [&] {
        say(QStringLiteral("max %1").arg(model.maxFingers()));
    });
#endif

    QSocketNotifier input(0, QSocketNotifier::Read);
    QObject::connect(&input, &QSocketNotifier::activated, [&] {
        std::string raw;
        if (!std::getline(std::cin, raw)) {
            app.quit();
            return;
        }
        const QStringList words = QString::fromStdString(raw).split(' ', Qt::SkipEmptyParts);
        const QString command = words.value(0);
        if (command == "state") {
            state("state");
#ifdef DCC_FINGER_CHOICE
        } else if (command == "enroll" && words.size() > 1) {
            controller.startEnrollFinger(words.value(1));
            say("done enroll");
        } else if (command == "free") {
            controller.refreshFreeFingers();
#else
        } else if (command == "free" || (command == "enroll" && words.size() > 1)) {
            say("unsupported");
#endif
        } else if (command == "enroll") {
            controller.startEnroll();
            say("done enroll");
        } else if (command == "stop") {
            controller.stopEnroll();
            say("done stop");
        } else if (command == "rename") {
            controller.rename(words.value(1), words.value(2));
            say("done rename");
        } else if (command == "remove") {
            controller.remove(words.value(1));
            say("done remove");
        } else if (command == "quit") {
            app.quit();
        }
    });

    // The driver information arrives asynchronously after construction.
    QTimer::singleShot(500, [&] { state("ready"); });
    return app.exec();
}
