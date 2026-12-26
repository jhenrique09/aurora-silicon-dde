// SPDX-License-Identifier: GPL-3.0-or-later
//
// Shows AddFingerDialog.qml of dde-control-center, with the real model and
// controller behind it, and drives it from standard input with key and
// mouse events.  Meant for the offscreen platform.  DIALOG_QM names a
// translation to load, DIALOG_DARK selects the dark theme.
//
// Commands, one per line:
//   show                  open the dialog, or show it again after it hid
//   dialog                print what the first page looks like
//   choose FINGER         select a finger with the arrow keys
//   click FINGER          click a finger on the picture
//   hover FINGER          move the mouse over a finger on the picture
//   next                  click "Next"
//   retry                 click "Retry Enroll"
//   leave                 give the focus to another window
//   late                  from now on, deliver the focus change caused by
//                         hiding the dialog only after it is shown again
//
// The offscreen platform leaves the focus alone when a window hides.  Under a
// compositor it goes to another window and comes back when the dialog shows
// again, which the dialog has to tell from the user leaving it; this is
// imitated with a second window.
//
//   shot FILE             save a picture of the window
//   quit

#include "operation/charamangermodel.h"
#include "operation/charamangerworker.h"
#include "operation/fingerprintauthcontroller.h"

#include <DGuiApplicationHelper>

#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickItem>
#include <QQuickStyle>
#include <QQuickWindow>
#include <QSocketNotifier>
#include <QStringList>
#include <QTest>
#include <QTimer>
#include <QTranslator>

#include <iostream>
#include <string>

DGUI_USE_NAMESPACE
using namespace dccV25;

static void say(const QString &line)
{
    std::cout << line.toStdString() << std::endl;
}

// What the plugin exposes to QML as dccData, reduced to what the dialog uses.
class DccData : public QObject
{
    Q_OBJECT
    Q_PROPERTY(CharaMangerModel *model MEMBER m_model CONSTANT)
    Q_PROPERTY(FingerprintAuthController *fingerprintController MEMBER m_controller CONSTANT)
public:
    CharaMangerModel *m_model = new CharaMangerModel(this);
    CharaMangerWorker *m_worker = new CharaMangerWorker(m_model, this);
    FingerprintAuthController *m_controller = new FingerprintAuthController(m_model, m_worker, this);
};

static QQuickItem *findButton(QQuickItem *parent, const QString &text)
{
    for (QQuickItem *child : parent->childItems()) {
        if (child->isVisible() && child->inherits("QQuickAbstractButton")
            && child->property("text").toString() == text)
            return child;
        if (QQuickItem *found = findButton(child, text))
            return found;
    }
    return nullptr;
}

// Where to click a finger: the middle of what its outline contains.
static QPoint fingerPoint(QQuickItem *shape)
{
    QList<QPointF> inside;
    for (int y = 0; y < shape->height(); y += 4) {
        for (int x = 0; x < shape->width(); x += 4) {
            if (shape->contains(QPointF(x, y)))
                inside << QPointF(x, y);
        }
    }
    return inside.isEmpty() ? QPoint(-1, -1) : shape->mapToScene(inside.at(inside.size() / 2)).toPoint();
}

static QQuickItem *findNamed(QQuickItem *parent, const QString &name)
{
    for (QQuickItem *child : parent->childItems()) {
        if (child->objectName() == name)
            return child;
        if (QQuickItem *found = findNamed(child, name))
            return found;
    }
    return nullptr;
}

static void click(QQuickWindow *window, QQuickItem *item)
{
    const QPointF center(item->width() / 2, item->height() / 2);
    QTest::mouseClick(window, Qt::LeftButton, Qt::NoModifier, item->mapToScene(center).toPoint());
}

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    app.setQuitOnLastWindowClosed(false);
    QQuickStyle::setStyle("Chameleon");

    if (qEnvironmentVariableIsSet("DIALOG_DARK"))
        DGuiApplicationHelper::instance()->setPaletteType(DGuiApplicationHelper::DarkType);

    QTranslator translator;
    if (qEnvironmentVariableIsSet("DIALOG_QM") && translator.load(qEnvironmentVariable("DIALOG_QM")))
        app.installTranslator(&translator);

    qmlRegisterModule("org.deepin.dcc", 1, 0);
    qmlRegisterType<CharaMangerModel>("org.deepin.dcc.account.biometric", 1, 0, "CharaMangerModel");
    qmlRegisterAnonymousType<FingerprintAuthController>("org.deepin.dcc.account.biometric", 1);

    DccData data;
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty("dccData", &data);
    engine.load(QUrl::fromLocalFile(DIALOG_QML));
    if (engine.rootObjects().isEmpty())
        return 1;
    auto *window = qobject_cast<QQuickWindow *>(engine.rootObjects().constFirst());
    QQmlContext *ids = qmlContext(window);
    auto item = [&](const char *id) { return qobject_cast<QQuickItem *>(ids->objectForName(id)); };
    QQuickItem *selector = item("fingerSelector");
    QQuickItem *pages = item("listview");
    if (!window || !selector || !pages)
        return 1;
    auto button = [&](const char *source) {
        return findButton(window->contentItem(), QCoreApplication::translate("AddFingerDialog", source));
    };

    QObject::connect(data.m_model, &CharaMangerModel::freeFingersChanged, [] { say("fingers"); });
    QObject::connect(data.m_model, &CharaMangerModel::enrollResult, [](CharaMangerModel::EnrollResult result) {
        say(QStringLiteral("result %1").arg(int(result)));
    });

    QObject::connect(data.m_model, &CharaMangerModel::enrollDisconnected, [] { say("disconnected"); });
    QObject::connect(data.m_model, &CharaMangerModel::enrollCompleted, [] { say("completed"); });

    QWindow other;
    bool late = false;
    bool wasShown = false;
    QObject::connect(window, &QWindow::visibleChanged, &other, [&](bool visible) {
        if (!visible && !late) {
            other.show();
            other.requestActivate();
        } else if (visible && late && wasShown) {
            other.show();
            other.requestActivate();
            window->requestActivate();
        }
        wasShown = wasShown || visible;
    }, Qt::QueuedConnection);

    QSocketNotifier input(0, QSocketNotifier::Read);
    QObject::connect(&input, &QSocketNotifier::activated, [&] {
        std::string raw;
        if (!std::getline(std::cin, raw)) {
            app.exit();     // quit() would ask the dialog first
            return;
        }
        const QStringList words = QString::fromStdString(raw).split(' ', Qt::SkipEmptyParts);
        const QString command = words.value(0);
        if (command == "show") {
            window->show();
        } else if (command == "dialog") {
            QQuickItem *next = button("Next");
            say(QStringLiteral("dialog window=%1 active=%2 page=%3 selector=%4 next=%5 finger=%6 shown=%7 list=%8")
                    .arg(window->isVisible())
                    .arg(window->isActive())
                    .arg(pages->property("currentIndex").toInt())
                    .arg(selector->isVisible())
                    .arg(next && next->isEnabled())
                    .arg(window->property("finger").toString(),
                         selector->property("text").toString().replace(' ', '_'),
                         selector->property("freeFingers").toStringList().join('|')));
        } else if (command == "choose") {
            selector->forceActiveFocus();
            for (int i = 0; i < 10 && window->property("finger").toString() != words.value(1); ++i)
                QTest::keyClick(window, Qt::Key_Right);
            say("done choose");
        } else if (command == "click" || command == "hover") {
            const QPoint point = fingerPoint(findNamed(selector, words.value(1)));
            QTest::mouseMove(window, point);
            if (command == "click")
                QTest::mouseClick(window, Qt::LeftButton, Qt::NoModifier, point);
            say("done " + command);
        } else if (command == "next" || command == "retry") {
            if (QQuickItem *target = button(command == "next" ? "Next" : "Retry Enroll"))
                click(window, target);
            say("done " + command);
        } else if (command == "leave") {
            other.show();
            other.requestActivate();
            say("done leave");
        } else if (command == "late") {
            late = true;
            say("done late");
        } else if (command == "shot") {
            window->grabWindow().save(words.value(1));
            say("done shot");
        } else if (command == "quit") {
            app.exit();
        }
    });

    QTimer::singleShot(500, [] { say("ready "); });
    return app.exec();
}

#include "dialog.moc"
