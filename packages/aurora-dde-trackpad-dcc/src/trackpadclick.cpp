// SPDX-License-Identifier: GPL-3.0-or-later
#include "trackpadclick.h"

#include <QLoggingCategory>
#include <QProcess>
#include <QTimer>

Q_LOGGING_CATEGORY(lcTrackpad, "aurora.dde.trackpad", QtInfoMsg)

namespace {
// Status reported when a program could not be run at all. pkexec itself uses
// 127 for "not authorized" and 126 for a dismissed authentication dialog.
const int CannotRun = 127;
}

bool TrackpadClick::State::operator==(const State &other) const
{
    return available == other.available && reason == other.reason && level == other.level
            && forceAvailable == other.forceAvailable && forceLive == other.forceLive
            && forceSaved == other.forceSaved;
}

TrackpadClick::TrackpadClick(QObject *parent)
    : TrackpadClick(QString::fromUtf8(TRACKPAD_HELPER), QString::fromUtf8(TRACKPAD_PKEXEC), parent)
{
}

TrackpadClick::TrackpadClick(const QString &helper, const QString &pkexec, QObject *parent)
    : QObject(parent)
    , m_helper(helper)
    , m_pkexec(pkexec)
{
    // Nothing runs here: the Control Center creates this object in a worker
    // thread and moves it to the main thread afterwards.
}

// The only values the helper accepts.
QStringList TrackpadClick::levels()
{
    return { QStringLiteral("light"), QStringLiteral("medium"), QStringLiteral("firm") };
}

QStringList TrackpadClick::keys()
{
    return { QStringLiteral("none"), QStringLiteral("info"), QStringLiteral("f13") };
}

void TrackpadClick::refresh()
{
    // A read that has not started yet will already see the newest state.
    for (int i = m_running ? 1 : 0; i < m_queue.size(); ++i) {
        if (m_queue.at(i).kind == Job::Read) {
            return;
        }
    }
    m_queue.append(Job {});
    next();
}

void TrackpadClick::setLevel(const QString &level)
{
    if (levels().contains(level)) {
        enqueueWrite(QStringLiteral("level"), level);
    }
}

void TrackpadClick::setForceKey(const QString &key)
{
    if (keys().contains(key)) {
        enqueueWrite(QStringLiteral("force"), key);
    }
}

void TrackpadClick::clearError()
{
    setError(QString());
}

void TrackpadClick::enqueueWrite(const QString &setting, const QString &value)
{
    // Never offer a change for something the helper did not report.
    if (!m_state.available || (setting == QLatin1String("force") && !m_state.forceAvailable)) {
        return;
    }
    Job job;
    job.kind = Job::Write;
    job.setting = setting;
    job.value = value;
    m_queue.append(job);
    if (++m_writes == 1) {
        Q_EMIT busyChanged();
    }
    next();
}

void TrackpadClick::next()
{
    if (m_running || m_queue.isEmpty()) {
        return;
    }
    m_running = true;
    m_pending = State {};
    m_writeStatus = 0;
    const Job &job = m_queue.first();
    if (job.kind == Job::Write) {
        m_step = WriteStep;
        const QString argument = job.setting == QLatin1String("force")
                ? QStringLiteral("force-") + job.value : job.value;
        run(m_pkexec, { QStringLiteral("--disable-internal-agent"), m_helper, argument }, -1);
    } else {
        m_step = LevelStep;
        run(m_helper, {}, m_readTimeout);
    }
}

void TrackpadClick::run(const QString &program, const QStringList &arguments, int timeout)
{
    auto *process = new QProcess(this);
    m_process = process;
    process->setProgram(program);
    process->setArguments(arguments);
    process->setStandardInputFile(QProcess::nullDevice());

    // Exactly one of the two signals ends a command: errorOccurred when it
    // could not start, finished otherwise (also after a crash or a kill).
    connect(process, &QProcess::finished, this, [this, process](int code, QProcess::ExitStatus status) {
        const QByteArray output = process->readAllStandardOutput();
        const QByteArray errors = process->readAllStandardError();
        process->deleteLater();
        finished(status == QProcess::NormalExit ? code : -1, output, errors);
    });
    connect(process, &QProcess::errorOccurred, this, [this, process](QProcess::ProcessError error) {
        if (error != QProcess::FailedToStart) {
            return;
        }
        const QByteArray errors = process->errorString().toLocal8Bit();
        process->deleteLater();
        finished(CannotRun, {}, errors);
    });
    if (timeout > 0) {
        QTimer::singleShot(timeout, process, [process]() {
            process->kill();
        });
    }
    process->start(QIODevice::ReadOnly);
}

void TrackpadClick::finished(int status, const QByteArray &output, const QByteArray &errors)
{
    m_process = nullptr;
    const QString text = QString::fromLocal8Bit(output).trimmed();
    QString message = QString::fromLocal8Bit(errors).trimmed();
    if (message.isEmpty()) {
        message = status < 0 ? QStringLiteral("helper did not finish")
                             : QStringLiteral("helper exited with status %1").arg(status);
    }

    switch (m_step) {
    case WriteStep:
        // Read back in every case: the helper restores the old level when a
        // change fails, and a refused change leaves everything as it was.
        m_writeStatus = status;
        if (status != 0) {
            qCWarning(lcTrackpad) << "change failed with status" << status << message;
        }
        m_step = LevelStep;
        run(m_helper, {}, m_readTimeout);
        return;
    case LevelStep:
        if (status == 0 && levels().contains(text)) {
            m_pending.available = true;
            m_pending.level = text;
            m_step = ForceStep;
            run(m_helper, { QStringLiteral("--force") }, m_readTimeout);
            return;
        }
        m_pending.reason = status == 0 ? QStringLiteral("Unexpected helper output") : message;
        break;
    case ForceStep: {
        const QStringList names = text.split(QLatin1Char(' '), Qt::SkipEmptyParts);
        if (status == 0 && names.size() == 2 && keys().contains(names.at(0))
            && keys().contains(names.at(1))) {
            m_pending.forceAvailable = true;
            m_pending.forceLive = names.at(0);
            m_pending.forceSaved = names.at(1);
        } else {
            qCInfo(lcTrackpad) << "Force Click key not available:"
                               << (status == 0 ? QStringLiteral("Unexpected helper output") : message);
        }
        break;
    }
    }

    const Job job = m_queue.takeFirst();
    m_running = false;
    commit(m_pending);

    if (job.kind == Job::Write) {
        const QString now = job.setting == QLatin1String("force")
                ? (m_state.forceAvailable ? m_state.forceSaved : QString())
                : m_state.level;
        if (m_writeStatus == 126 || m_writeStatus == CannotRun) {
            setError(QStringLiteral("permission"));
        } else if (m_writeStatus != 0 || now != job.value) {
            setError(QStringLiteral("write"));
        } else {
            setError(QString());
        }
        if (--m_writes == 0) {
            Q_EMIT busyChanged();
        }
    }
    Q_EMIT refreshed();
    next();
}

void TrackpadClick::commit(const State &state)
{
    if (state == m_state) {
        return;
    }
    if (state.available != m_state.available || state.reason != m_state.reason) {
        if (state.available) {
            qCInfo(lcTrackpad) << "click settings available";
        } else {
            qCInfo(lcTrackpad) << "click settings not available:" << state.reason;
        }
    }
    m_state = state;
    Q_EMIT stateChanged();
}

void TrackpadClick::setError(const QString &error)
{
    if (error != m_error) {
        m_error = error;
        Q_EMIT errorChanged();
    }
}
