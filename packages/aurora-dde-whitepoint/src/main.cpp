// SPDX-License-Identifier: GPL-2.0-or-later
//
// aurora-dde-whitepoint: the white point of the screens follows the colour of
// the ambient light, on the Treeland compositor.
//
// Reads the ambient light sensor through iio-sensor-proxy, runs the ambient
// white point policy of Aurora Silicon's KWin (ambientwhitepoint.cpp) and
// hands the result to Treeland as a transient white point
// (treeland_output_white_point_manager_v1). Treeland shows the warmer of the
// white point and the night light, so the two never fight.

#include "ambientwhitepoint.h"
#include "whitepointmap.h"

#include "treeland-output-white-point-unstable-v1-client-protocol.h"

#include <systemd/sd-bus.h>
#include <wayland-client.h>

#include <poll.h>
#include <signal.h>
#include <sys/inotify.h>
#include <sys/signalfd.h>
#include <sys/stat.h>
#include <sys/timerfd.h>
#include <unistd.h>

#include <cerrno>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <optional>
#include <sstream>
#include <string>

using AmbientWhitePoint::AmbientPolicy;

namespace {

constexpr const char *programName = "aurora-dde-whitepoint";
constexpr const char *sensorService = "net.hadess.SensorProxy";
constexpr const char *sensorPath = "/net/hadess/SensorProxy";
constexpr const char *sensorInterface = "net.hadess.SensorProxy";

void logLine(const char *format, ...) __attribute__((format(printf, 1, 2)));
void logLine(const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    std::vfprintf(stderr, format, arguments);
    va_end(arguments);
    std::fputc('\n', stderr);
}

// ---- Settings and status files ------------------------------------------

std::string environment(const char *name)
{
    const char *value = std::getenv(name);
    return value ? value : "";
}

std::string configDirectory()
{
    std::string base = environment("XDG_CONFIG_HOME");
    if (base.empty()) {
        base = environment("HOME") + "/.config";
    }
    return base + "/" + programName;
}

std::string configFile()
{
    return configDirectory() + "/config";
}

std::string statusFile()
{
    const std::string runtime = environment("XDG_RUNTIME_DIR");
    return runtime.empty() ? std::string() : runtime + "/" + programName + "/status";
}

void makeDirectories(const std::string &path)
{
    for (size_t slash = path.find('/', 1); slash != std::string::npos; slash = path.find('/', slash + 1)) {
        mkdir(path.substr(0, slash).c_str(), 0755);
    }
    mkdir(path.c_str(), 0700);
}

// Off until the file says "enabled=true": the desktop has no switch for it
// yet, so the user turns it on with "aurora-dde-whitepoint enable".
bool readEnabled()
{
    std::ifstream file(configFile());
    std::string line;
    bool enabled = false;
    while (std::getline(file, line)) {
        if (line.rfind("enabled=", 0) == 0) {
            const std::string value = line.substr(8);
            enabled = !(value == "false" || value == "0" || value == "no" || value == "off");
        }
    }
    return enabled;
}

bool writeFileAtomically(const std::string &path, const std::string &content)
{
    const std::string temporary = path + ".tmp";
    {
        std::ofstream file(temporary, std::ios::trunc);
        file << content;
        if (!file.good()) {
            return false;
        }
    }
    return std::rename(temporary.c_str(), path.c_str()) == 0;
}

// ---- The daemon ----------------------------------------------------------

struct Daemon
{
    // Compositor
    wl_display *display = nullptr;
    wl_registry *registry = nullptr;
    treeland_output_white_point_manager_v1 *manager = nullptr;
    uint32_t managerName = 0;
    std::optional<uint32_t> compositorState;
    int sentKelvin = 0; // 0: no white point set

    // Sensor
    sd_bus *bus = nullptr;
    bool sensorPresent = false;
    bool hasAmbientLight = false;
    std::string unit;
    std::optional<double> lux;
    std::optional<double> kelvin;
    bool sensorHeld = false;
    bool colorSensor = false;
    std::string iioDirectory = "/sys/bus/iio/devices";

    // Policy
    bool enabled = false;
    AmbientPolicy policy;
    int tickTimer = -1;
    int stepTimer = -1;
    bool tickRunning = false;
    bool stepRunning = false;

    bool verbose = false;
    std::string lastStatus;

    bool wanted() const
    {
        return enabled && manager && colorSensor;
    }

    void setTimer(int fd, bool &running, bool run, double seconds);
    void requestProperties();
    void claim(bool hold);
    void update();
    void tick();
    void step(uint64_t expirations);
    void apply();
    void writeStatus();
    void shutdown();
};

void Daemon::setTimer(int fd, bool &running, bool run, double seconds)
{
    if (running == run) {
        return;
    }
    running = run;
    itimerspec spec{};
    if (run) {
        spec.it_interval.tv_nsec = long(seconds * 1e9);
        spec.it_value = spec.it_interval;
    }
    timerfd_settime(fd, 0, &spec, nullptr);
}

// ---- Sensor --------------------------------------------------------------

void readProperties(Daemon *daemon, sd_bus_message *message)
{
    if (sd_bus_message_enter_container(message, 'a', "{sv}") < 0) {
        return;
    }
    while (sd_bus_message_enter_container(message, 'e', "sv") > 0) {
        const char *name = nullptr;
        const char *type = nullptr;
        if (sd_bus_message_read(message, "s", &name) < 0
            || sd_bus_message_peek_type(message, nullptr, &type) < 0) {
            break;
        }
        const std::string property = name;
        const std::string signature = type ? type : "";
        if (property == "HasAmbientLight" && signature == "b") {
            int value = 0;
            sd_bus_message_read(message, "v", "b", &value);
            daemon->hasAmbientLight = value;
        } else if (property == "LightLevelUnit" && signature == "s") {
            const char *value = nullptr;
            sd_bus_message_read(message, "v", "s", &value);
            daemon->unit = value ? value : "";
        } else if (property == "LightLevel" && signature == "d") {
            double value = 0;
            sd_bus_message_read(message, "v", "d", &value);
            daemon->lux = value;
        } else if (property == "ColorTemperature" && signature == "d") {
            double value = 0;
            sd_bus_message_read(message, "v", "d", &value);
            // 0 means the sensor has no colour channel, or no reading yet.
            if (std::isfinite(value) && value > 0) {
                daemon->kelvin = value;
            } else {
                daemon->kelvin.reset();
            }
        } else {
            sd_bus_message_skip(message, "v");
        }
        sd_bus_message_exit_container(message);
    }
    sd_bus_message_exit_container(message);
}

int onGetAll(sd_bus_message *reply, void *userdata, sd_bus_error *)
{
    auto *daemon = static_cast<Daemon *>(userdata);
    if (sd_bus_message_is_method_error(reply, nullptr)) {
        const sd_bus_error *error = sd_bus_message_get_error(reply);
        if (daemon->sensorPresent || daemon->verbose) {
            logLine("iio-sensor-proxy is not available: %s", error ? error->message : "unknown error");
        }
        daemon->sensorPresent = false;
        daemon->hasAmbientLight = false;
    } else {
        daemon->sensorPresent = true;
        readProperties(daemon, reply);
    }
    daemon->update();
    return 0;
}

void Daemon::requestProperties()
{
    const int result = sd_bus_call_method_async(bus, nullptr, sensorService, sensorPath,
                                                "org.freedesktop.DBus.Properties", "GetAll",
                                                onGetAll, this, "s", sensorInterface);
    if (result < 0) {
        logLine("cannot query iio-sensor-proxy: %s", std::strerror(-result));
    }
}

int onPropertiesChanged(sd_bus_message *message, void *userdata, sd_bus_error *)
{
    auto *daemon = static_cast<Daemon *>(userdata);
    const char *interface = nullptr;
    if (sd_bus_message_read(message, "s", &interface) < 0 || std::strcmp(interface, sensorInterface) != 0) {
        return 0;
    }
    const bool hadAmbientLight = daemon->hasAmbientLight;
    readProperties(daemon, message);
    if (hadAmbientLight != daemon->hasAmbientLight) {
        daemon->update();
    }
    return 0;
}

int onNameOwnerChanged(sd_bus_message *message, void *userdata, sd_bus_error *)
{
    auto *daemon = static_cast<Daemon *>(userdata);
    const char *name = nullptr;
    const char *oldOwner = nullptr;
    const char *newOwner = nullptr;
    if (sd_bus_message_read(message, "sss", &name, &oldOwner, &newOwner) < 0
        || std::strcmp(name, sensorService) != 0) {
        return 0;
    }
    // A claim does not outlive the service that granted it.
    daemon->sensorPresent = false;
    daemon->hasAmbientLight = false;
    daemon->sensorHeld = false;
    daemon->lux.reset();
    daemon->kelvin.reset();
    daemon->unit.clear();
    if (newOwner && *newOwner) {
        daemon->requestProperties();
    } else {
        daemon->update();
    }
    return 0;
}

int onClaimReply(sd_bus_message *reply, void *userdata, sd_bus_error *)
{
    auto *daemon = static_cast<Daemon *>(userdata);
    if (sd_bus_message_is_method_error(reply, nullptr)) {
        const sd_bus_error *error = sd_bus_message_get_error(reply);
        logLine("iio-sensor-proxy refused the request: %s", error ? error->message : "unknown error");
    } else if (daemon->sensorHeld) {
        // The readings are only kept up to date while the sensor is claimed;
        // fetch the first ones instead of waiting for them to change.
        daemon->requestProperties();
    }
    return 0;
}

void Daemon::claim(bool hold)
{
    sensorHeld = hold;
    const int result = sd_bus_call_method_async(bus, nullptr, sensorService, sensorPath, sensorInterface,
                                                hold ? "ClaimLight" : "ReleaseLight",
                                                onClaimReply, this, "");
    if (result < 0) {
        logLine("cannot reach iio-sensor-proxy: %s", std::strerror(-result));
    }
    if (!hold) {
        lux.reset();
        kelvin.reset();
    }
    if (verbose) {
        logLine("light sensor %s", hold ? "claimed" : "released");
    }
}

// ---- Policy --------------------------------------------------------------

// Claims the light sensor and runs the policy while wanted; otherwise lets
// the white point return to neutral, then stops and releases the sensor. A
// light sensor without a colour channel is never claimed. Same flow as
// NightLightManager::updateAmbient() of the KWin patch.
void Daemon::update()
{
    colorSensor = sensorPresent && hasAmbientLight
        && AmbientWhitePoint::ambientColorChannelPresent(iioDirectory);
    const bool want = wanted();
    if (want && !sensorHeld) {
        claim(true);
    }
    if (!manager) {
        // Nothing to fade on. Start again from neutral when the compositor
        // offers the white point again.
        policy.reset();
        sentKelvin = 0;
        setTimer(stepTimer, stepRunning, false, 0);
        setTimer(tickTimer, tickRunning, false, 0);
    } else if (want || !policy.isNeutral()) {
        setTimer(tickTimer, tickRunning, true, AmbientPolicy::tickSeconds);
    }
    if (!want && sensorHeld && sensorPresent) {
        claim(false);
    }
    writeStatus();
}

void Daemon::tick()
{
    const bool want = wanted();
    // The policy needs the illuminance in lux.
    const bool valid = want && lux && kelvin && unit == "lux";

    policy.sample(!want, valid, valid ? *lux : 0, valid ? *kelvin : 0);
    // A new target ramps at a finer step than the sampling.
    if (!policy.isSettled()) {
        setTimer(stepTimer, stepRunning, true, AmbientPolicy::stepSeconds);
    }
    if (!want && policy.isSettled() && policy.isNeutral()) {
        policy.reset();
        setTimer(tickTimer, tickRunning, false, 0);
        apply();
    }
    writeStatus();
}

void Daemon::step(uint64_t expirations)
{
    policy.advance(double(expirations) * AmbientPolicy::stepSeconds);
    if (policy.isSettled()) {
        setTimer(stepTimer, stepRunning, false, 0);
    }
    apply();
    if (policy.isSettled()) {
        writeStatus();
    }
}

void Daemon::apply()
{
    if (!manager) {
        return;
    }
    const int target = policy.isNeutral() ? 0 : compositorKelvin(policy.kelvin());
    // The neutral point needs no white point at all.
    const int kelvinToSend = target >= compositorNeutralK ? 0 : target;
    if (kelvinToSend == sentKelvin) {
        return;
    }
    if (kelvinToSend == 0) {
        treeland_output_white_point_manager_v1_unset(manager);
    } else {
        treeland_output_white_point_manager_v1_set_temperature(manager, uint32_t(kelvinToSend));
    }
    sentKelvin = kelvinToSend;
    if (verbose) {
        logLine("white point %d K", kelvinToSend);
    }
}

void Daemon::writeStatus()
{
    const std::string path = statusFile();
    if (path.empty()) {
        return;
    }
    const char *compositor = !manager ? "no-white-point-protocol"
        : !compositorState ? "idle"
        : *compositorState == TREELAND_OUTPUT_WHITE_POINT_MANAGER_V1_STATE_APPLIED ? "applied"
        : *compositorState == TREELAND_OUTPUT_WHITE_POINT_MANAGER_V1_STATE_UNSUPPORTED ? "unsupported"
        : "idle";
    const char *sensor = !sensorPresent ? "no-iio-sensor-proxy"
        : !hasAmbientLight ? "no-light-sensor"
        : !colorSensor ? "no-colour-channel"
        : "ok";
    std::ostringstream status;
    status << "enabled=" << (enabled ? "true" : "false") << '\n'
           << "compositor=" << compositor << '\n'
           << "sensor=" << sensor << '\n'
           << "sensor_claimed=" << (sensorHeld ? "true" : "false") << '\n';
    char number[64];
    if (lux && unit == "lux") {
        std::snprintf(number, sizeof(number), "%.1f", *lux);
        status << "ambient_lux=" << number << '\n';
    }
    if (kelvin) {
        std::snprintf(number, sizeof(number), "%.0f", *kelvin);
        status << "ambient_kelvin=" << number << '\n';
    }
    std::snprintf(number, sizeof(number), "%.0f", policy.kelvin());
    status << "policy_kelvin=" << number << '\n'
           << "white_point_kelvin=" << sentKelvin << '\n';
    if (status.str() == lastStatus) {
        return;
    }
    lastStatus = status.str();
    writeFileAtomically(path, lastStatus);
}

void Daemon::shutdown()
{
    if (manager && !wl_display_get_error(display)) {
        // Destroying the object removes the white point on the compositor
        // side; say so explicitly for good measure.
        treeland_output_white_point_manager_v1_unset(manager);
        treeland_output_white_point_manager_v1_destroy(manager);
        manager = nullptr;
        wl_display_roundtrip(display);
    }
    if (sensorHeld && sensorPresent) {
        sd_bus_error error = SD_BUS_ERROR_NULL;
        sd_bus_call_method(bus, sensorService, sensorPath, sensorInterface, "ReleaseLight", &error, nullptr, "");
        sd_bus_error_free(&error);
    }
    const std::string path = statusFile();
    if (!path.empty()) {
        unlink(path.c_str());
    }
}

// ---- Compositor ----------------------------------------------------------

void onState(void *data, treeland_output_white_point_manager_v1 *, uint32_t state)
{
    auto *daemon = static_cast<Daemon *>(data);
    if (state == TREELAND_OUTPUT_WHITE_POINT_MANAGER_V1_STATE_UNSUPPORTED) {
        logLine("the compositor holds the white point, but no output can show it");
    } else if (daemon->verbose || (daemon->compositorState
                                   && *daemon->compositorState == TREELAND_OUTPUT_WHITE_POINT_MANAGER_V1_STATE_UNSUPPORTED)) {
        logLine("white point %s", state == TREELAND_OUTPUT_WHITE_POINT_MANAGER_V1_STATE_APPLIED ? "applied" : "removed");
    }
    daemon->compositorState = state;
    daemon->writeStatus();
}

const treeland_output_white_point_manager_v1_listener managerListener = {
    onState,
};

void onGlobal(void *data, wl_registry *registry, uint32_t name, const char *interface, uint32_t)
{
    auto *daemon = static_cast<Daemon *>(data);
    if (daemon->manager || std::strcmp(interface, treeland_output_white_point_manager_v1_interface.name) != 0) {
        return;
    }
    daemon->manager = static_cast<treeland_output_white_point_manager_v1 *>(
        wl_registry_bind(registry, name, &treeland_output_white_point_manager_v1_interface, 1));
    daemon->managerName = name;
    treeland_output_white_point_manager_v1_add_listener(daemon->manager, &managerListener, daemon);
    daemon->update();
}

void onGlobalRemove(void *data, wl_registry *, uint32_t name)
{
    auto *daemon = static_cast<Daemon *>(data);
    if (!daemon->manager || name != daemon->managerName) {
        return;
    }
    treeland_output_white_point_manager_v1_destroy(daemon->manager);
    daemon->manager = nullptr;
    daemon->compositorState.reset();
    logLine("the compositor withdrew the white point protocol");
    daemon->update();
}

const wl_registry_listener registryListener = {
    onGlobal,
    onGlobalRemove,
};

// ---- Main loop -----------------------------------------------------------

uint64_t drain(int fd)
{
    uint64_t expirations = 0;
    if (read(fd, &expirations, sizeof(expirations)) != sizeof(expirations)) {
        return 0;
    }
    return expirations;
}

int run(bool verbose)
{
    Daemon daemon;
    daemon.verbose = verbose;
    if (const std::string directory = environment("AURORA_DDE_WHITEPOINT_IIO_DIR"); !directory.empty()) {
        daemon.iioDirectory = directory; // for the tests
    }

    daemon.display = wl_display_connect(nullptr);
    if (!daemon.display) {
        // Not a Wayland session, or the compositor is not up: nothing to do
        // here, and nothing a restart would change.
        logLine("no Wayland compositor to talk to (WAYLAND_DISPLAY=%s); exiting",
                environment("WAYLAND_DISPLAY").c_str());
        return 0;
    }

    int result = sd_bus_open_system(&daemon.bus);
    if (result < 0) {
        logLine("cannot connect to the system bus: %s", std::strerror(-result));
        return 1;
    }

    sigset_t signals;
    sigemptyset(&signals);
    sigaddset(&signals, SIGTERM);
    sigaddset(&signals, SIGINT);
    sigprocmask(SIG_BLOCK, &signals, nullptr);
    const int signalFd = signalfd(-1, &signals, SFD_CLOEXEC | SFD_NONBLOCK);

    daemon.tickTimer = timerfd_create(CLOCK_MONOTONIC, TFD_CLOEXEC | TFD_NONBLOCK);
    daemon.stepTimer = timerfd_create(CLOCK_MONOTONIC, TFD_CLOEXEC | TFD_NONBLOCK);

    makeDirectories(configDirectory());
    if (const std::string status = statusFile(); !status.empty()) {
        makeDirectories(status.substr(0, status.rfind('/')));
    }
    const int inotifyFd = inotify_init1(IN_CLOEXEC | IN_NONBLOCK);
    inotify_add_watch(inotifyFd, configDirectory().c_str(),
                      IN_CLOSE_WRITE | IN_MOVED_TO | IN_MOVED_FROM | IN_DELETE | IN_CREATE);
    daemon.enabled = readEnabled();

    sd_bus_match_signal(daemon.bus, nullptr, sensorService, sensorPath,
                        "org.freedesktop.DBus.Properties", "PropertiesChanged",
                        onPropertiesChanged, &daemon);
    sd_bus_match_signal(daemon.bus, nullptr, "org.freedesktop.DBus", "/org/freedesktop/DBus",
                        "org.freedesktop.DBus", "NameOwnerChanged", onNameOwnerChanged, &daemon);
    daemon.requestProperties();

    daemon.registry = wl_display_get_registry(daemon.display);
    wl_registry_add_listener(daemon.registry, &registryListener, &daemon);
    if (wl_display_roundtrip(daemon.display) < 0) {
        logLine("lost the connection to the compositor");
        return 1;
    }
    if (!daemon.manager) {
        logLine("the compositor does not offer %s; the white point stays as it is until it does",
                treeland_output_white_point_manager_v1_interface.name);
    }
    logLine("started, ambient white point %s", daemon.enabled ? "enabled" : "disabled");
    daemon.update();

    int exitCode = 0;
    for (;;) {
        while (sd_bus_process(daemon.bus, nullptr) > 0) {
        }
        while (wl_display_prepare_read(daemon.display) != 0) {
            wl_display_dispatch_pending(daemon.display);
        }
        if (wl_display_flush(daemon.display) < 0 && errno != EAGAIN) {
            wl_display_cancel_read(daemon.display);
            logLine("lost the connection to the compositor");
            exitCode = 1;
            break;
        }

        uint64_t busTimeout = UINT64_MAX;
        sd_bus_get_timeout(daemon.bus, &busTimeout);
        int timeout = -1;
        if (busTimeout != UINT64_MAX) {
            timespec now{};
            clock_gettime(CLOCK_MONOTONIC, &now);
            const uint64_t nowMicroseconds = uint64_t(now.tv_sec) * 1000000 + uint64_t(now.tv_nsec) / 1000;
            timeout = busTimeout > nowMicroseconds ? int((busTimeout - nowMicroseconds) / 1000) + 1 : 0;
        }

        pollfd fds[] = {
            {wl_display_get_fd(daemon.display), POLLIN, 0},
            {sd_bus_get_fd(daemon.bus), short(sd_bus_get_events(daemon.bus)), 0},
            {daemon.tickTimer, POLLIN, 0},
            {daemon.stepTimer, POLLIN, 0},
            {inotifyFd, POLLIN, 0},
            {signalFd, POLLIN, 0},
        };
        const int ready = poll(fds, std::size(fds), timeout);
        if (ready < 0 && errno != EINTR) {
            wl_display_cancel_read(daemon.display);
            logLine("poll failed: %s", std::strerror(errno));
            exitCode = 1;
            break;
        }

        if (ready > 0 && (fds[0].revents & POLLIN)) {
            wl_display_read_events(daemon.display);
        } else {
            wl_display_cancel_read(daemon.display);
        }
        if (wl_display_dispatch_pending(daemon.display) < 0
            || (ready > 0 && (fds[0].revents & (POLLHUP | POLLERR)))) {
            logLine("lost the connection to the compositor");
            exitCode = 1;
            break;
        }
        if (ready <= 0) {
            continue;
        }
        if (fds[1].revents & (POLLHUP | POLLERR)) {
            logLine("lost the connection to the system bus");
            exitCode = 1;
            break;
        }
        if (fds[5].revents & POLLIN) {
            break;
        }
        if (fds[4].revents & POLLIN) {
            char buffer[4096];
            while (read(inotifyFd, buffer, sizeof(buffer)) > 0) {
            }
            const bool enabled = readEnabled();
            if (enabled != daemon.enabled) {
                daemon.enabled = enabled;
                logLine("ambient white point %s", enabled ? "enabled" : "disabled");
                daemon.update();
            }
        }
        if (fds[2].revents & POLLIN) {
            if (drain(daemon.tickTimer) > 0 && daemon.tickRunning) {
                daemon.tick();
            }
        }
        if (fds[3].revents & POLLIN) {
            const uint64_t expirations = drain(daemon.stepTimer);
            if (expirations > 0 && daemon.stepRunning) {
                daemon.step(expirations);
            }
        }
    }

    daemon.shutdown();
    sd_bus_flush(daemon.bus);
    sd_bus_unref(daemon.bus);
    if (!wl_display_get_error(daemon.display)) {
        wl_display_flush(daemon.display);
    }
    wl_display_disconnect(daemon.display);
    return exitCode;
}

// ---- Command line --------------------------------------------------------

int setEnabled(bool enabled)
{
    makeDirectories(configDirectory());
    if (!writeFileAtomically(configFile(), enabled ? "enabled=true\n" : "enabled=false\n")) {
        std::fprintf(stderr, "%s: cannot write %s: %s\n", programName, configFile().c_str(), std::strerror(errno));
        return 1;
    }
    std::printf("Ambient white point %s.\n", enabled ? "enabled" : "disabled");
    return 0;
}

int printStatus()
{
    std::printf("setting: %s (%s)\n", readEnabled() ? "enabled" : "disabled", configFile().c_str());
    std::ifstream file(statusFile());
    if (!file.good()) {
        std::printf("service: not running\n");
        return 0;
    }
    std::printf("service: running\n");
    std::string line;
    while (std::getline(file, line)) {
        if (line.rfind("enabled=", 0) != 0) {
            std::printf("  %s\n", line.c_str());
        }
    }
    return 0;
}

int usage(FILE *stream, int exitCode)
{
    std::fprintf(stream,
                 "Usage: %s [COMMAND]\n"
                 "\n"
                 "The white point of the screens follows the colour of the ambient light.\n"
                 "\n"
                 "Commands:\n"
                 "  run [--verbose]  run the service (default; started by the user unit)\n"
                 "  enable           turn the ambient white point on (it is off by default)\n"
                 "  disable          turn it off; the screens fade back within 2 s\n"
                 "  status           show the setting and what the service is doing\n",
                 programName);
    return exitCode;
}

} // namespace

int main(int argc, char **argv)
{
    const std::string command = argc > 1 ? argv[1] : "run";
    if (command == "run" || command == "--verbose") {
        const bool verbose = command == "--verbose" || (argc > 2 && std::strcmp(argv[2], "--verbose") == 0);
        return run(verbose);
    }
    if (command == "enable") {
        return setEnabled(true);
    }
    if (command == "disable") {
        return setEnabled(false);
    }
    if (command == "status") {
        return printStatus();
    }
    if (command == "-h" || command == "--help" || command == "help") {
        return usage(stdout, 0);
    }
    return usage(stderr, 2);
}
