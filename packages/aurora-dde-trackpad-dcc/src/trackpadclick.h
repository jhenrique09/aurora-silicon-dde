// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef TRACKPADCLICK_H
#define TRACKPADCLICK_H

#include <QList>
#include <QObject>
#include <QString>
#include <QStringList>

class QProcess;

// Click settings of the built-in Force Touch trackpad, as the helper of the
// aurora-dde-trackpad package reports them.
//
// Reads run the helper directly. Changes run it through pkexec, so the polkit
// action aurora-silicon-dde.trackpad.set-click decides who may make them.
// Every command runs asynchronously, one at a time, and every change is
// followed by a read: the values shown are always the ones the helper
// reported last, never the ones that were asked for.
class TrackpadClick : public QObject
{
    Q_OBJECT
    // False until the helper has answered with a click level. Stays false on
    // machines whose firmware plays the click, without a Force Touch trackpad
    // or without the helper: the page then shows nothing.
    Q_PROPERTY(bool available READ available NOTIFY stateChanged)
    // Why the settings are not available, in the helper's words. For logs.
    Q_PROPERTY(QString reason READ reason NOTIFY stateChanged)
    // "light", "medium" or "firm".
    Q_PROPERTY(QString level READ level NOTIFY stateChanged)
    // False when the Force Click key cannot be read (deep clicks disabled,
    // built-in driver, custom key): the control is then hidden.
    Q_PROPERTY(bool forceAvailable READ forceAvailable NOTIFY stateChanged)
    // "none", "info" or "f13". The live key is the one the driver registered
    // when it was loaded; the saved key is used from the next load.
    Q_PROPERTY(QString forceLive READ forceLive NOTIFY stateChanged)
    Q_PROPERTY(QString forceSaved READ forceSaved NOTIFY stateChanged)
    // A change is queued or running.
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)
    // Outcome of the last change: "" (applied), "permission" (pkexec refused
    // or could not run) or "write" (the helper failed or the value read back
    // is not the one asked for).
    Q_PROPERTY(QString error READ error NOTIFY errorChanged)

public:
    explicit TrackpadClick(QObject *parent = nullptr);
    TrackpadClick(const QString &helper, const QString &pkexec, QObject *parent = nullptr);

    bool available() const { return m_state.available; }
    QString reason() const { return m_state.reason; }
    QString level() const { return m_state.level; }
    bool forceAvailable() const { return m_state.forceAvailable; }
    QString forceLive() const { return m_state.forceLive; }
    QString forceSaved() const { return m_state.forceSaved; }
    bool busy() const { return m_writes > 0; }
    QString error() const { return m_error; }

    static QStringList levels();
    static QStringList keys();

    // Milliseconds after which a read is given up. Changes are not timed:
    // polkit may be asking the user for a password.
    void setReadTimeout(int msecs) { m_readTimeout = msecs; }

public Q_SLOTS:
    void refresh();
    void setLevel(const QString &level);
    void setForceKey(const QString &key);
    void clearError();

Q_SIGNALS:
    void stateChanged();
    void busyChanged();
    void errorChanged();
    // Emitted when a read has finished, whether or not anything changed.
    void refreshed();

private:
    struct State
    {
        bool available = false;
        QString reason;
        QString level;
        bool forceAvailable = false;
        QString forceLive;
        QString forceSaved;

        bool operator==(const State &other) const;
    };
    struct Job
    {
        enum Kind { Read, Write } kind = Read;
        // Write only: "level" or "force", and the value asked for.
        QString setting;
        QString value;
    };

    void enqueueWrite(const QString &setting, const QString &value);
    void next();
    void run(const QString &program, const QStringList &arguments, int timeout);
    void finished(int status, const QByteArray &output, const QByteArray &errors);
    void commit(const State &state);
    void setError(const QString &error);

    const QString m_helper;
    const QString m_pkexec;
    int m_readTimeout = 10000;

    QList<Job> m_queue;
    bool m_running = false;
    // Step of the job at the head of the queue.
    enum Step { WriteStep, LevelStep, ForceStep } m_step = LevelStep;
    QProcess *m_process = nullptr;
    int m_writeStatus = 0;
    State m_pending;
    int m_writes = 0;

    State m_state;
    QString m_error;
};

#endif // TRACKPADCLICK_H
