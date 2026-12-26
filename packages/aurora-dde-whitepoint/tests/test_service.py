#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Tests of the aurora-dde-whitepoint service.
#
# Everything runs in a private world started here: a bus that plays the
# system bus, a python-dbusmock net.hadess.SensorProxy on it, a fake
# /sys/bus/iio/devices, and tests/mock-compositor as the Wayland compositor.
# No sensor, no screen and no privilege is involved. The fades run in real
# time (2 s and 5 s), so the whole file takes about a minute.
#
# Usage: test_service.py BUILD_DIR

import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

import dbus

BUILD = os.path.abspath(sys.argv.pop(1) if len(sys.argv) > 1 else "build")
SERVICE = os.path.join(BUILD, "aurora-dde-whitepoint")
COMPOSITOR = os.path.join(BUILD, "mock-compositor")

SENSOR = "net.hadess.SensorProxy"
SENSOR_PATH = "/net/hadess/SensorProxy"
MOCK_IFACE = "org.freedesktop.DBus.Mock"

# The policy's 5000 K (its warm limit) on Treeland's scale; see whitepointmap.h
WARMEST = 5059

BUS_CONFIG = """<!DOCTYPE busconfig PUBLIC
 "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <type>system</type>
  <keep_umask/>
  <listen>unix:path={socket}</listen>
  <policy context="default">
    <allow user="*"/>
    <allow send_destination="*" eavesdrop="true"/>
    <allow eavesdrop="true"/>
    <allow own="*"/>
  </policy>
</busconfig>
"""


def wait_for(condition, timeout, what):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = condition()
        if value:
            return value
        time.sleep(0.05)
    raise AssertionError("timed out after %g s waiting for %s" % (timeout, what))


class World:
    """A system bus, a sensor, a compositor and the service."""

    def __init__(self, lux=300.0, kelvin=3000.0, colour_channel=True,
                 compositor_args=(), sensor=True, enabled=True):
        self.dir = tempfile.mkdtemp(prefix="whitepoint-test-")
        self.processes = []
        self.service = None
        self.env = dict(os.environ)
        self.env["XDG_RUNTIME_DIR"] = os.path.join(self.dir, "run")
        self.env["XDG_CONFIG_HOME"] = os.path.join(self.dir, "config")
        self.env["HOME"] = self.dir
        self.env["WAYLAND_DISPLAY"] = "whitepoint-test"
        os.mkdir(self.env["XDG_RUNTIME_DIR"], 0o700)
        if enabled:
            # The feature is off until the user turns it on.
            directory = os.path.join(self.env["XDG_CONFIG_HOME"], "aurora-dde-whitepoint")
            os.makedirs(directory)
            with open(os.path.join(directory, "config"), "w") as file:
                file.write("enabled=true\n")

        iio = os.path.join(self.dir, "iio")
        os.makedirs(os.path.join(iio, "iio:device0"))
        open(os.path.join(iio, "iio:device0", "in_illuminance_input"), "w").close()
        if colour_channel:
            open(os.path.join(iio, "iio:device0", "in_colortemp_input"), "w").close()
        self.env["AURORA_DDE_WHITEPOINT_IIO_DIR"] = iio

        socket = os.path.join(self.dir, "system-bus")
        config = os.path.join(self.dir, "bus.conf")
        with open(config, "w") as file:
            file.write(BUS_CONFIG.format(socket=socket))
        self.spawn(["dbus-daemon", "--config-file=" + config, "--nofork"])
        wait_for(lambda: os.path.exists(socket), 5, "the bus")
        self.env["DBUS_SYSTEM_BUS_ADDRESS"] = "unix:path=" + socket
        self.bus = dbus.bus.BusConnection(self.env["DBUS_SYSTEM_BUS_ADDRESS"])

        self.sensor = None
        if sensor:
            self.start_sensor(lux, kelvin)

        self.compositor_log = os.path.join(self.dir, "compositor.log")
        with open(self.compositor_log, "w") as log:
            self.compositor = self.spawn([COMPOSITOR, "whitepoint-test", *compositor_args],
                                         stdout=log)
        wait_for(lambda: "ready" in self.requests(), 5, "the compositor")

    def spawn(self, command, **kwargs):
        process = subprocess.Popen(command, env=self.env, **kwargs)
        self.processes.append(process)
        return process

    def start_sensor(self, lux, kelvin):
        self.sensor_process = self.spawn(
            [sys.executable, "-m", "dbusmock", "--system", SENSOR, SENSOR_PATH, SENSOR],
            stdout=subprocess.DEVNULL)
        wait_for(lambda: self.bus.name_has_owner(SENSOR), 10, "the sensor mock")
        self.sensor = dbus.Interface(self.bus.get_object(SENSOR, SENSOR_PATH), MOCK_IFACE)
        self.sensor.AddProperties(SENSOR, {
            "HasAmbientLight": dbus.Boolean(True),
            "LightLevelUnit": dbus.String("lux"),
            "LightLevel": dbus.Double(lux),
            "ColorTemperature": dbus.Double(kelvin),
            "HasAccelerometer": dbus.Boolean(False),
            "HasProximity": dbus.Boolean(False),
        })
        self.sensor.AddMethods(SENSOR, [
            ("ClaimLight", "", "", ""),
            ("ReleaseLight", "", "", ""),
        ])
        # The mock is on the bus before it has its properties; announce them
        # the way iio-sensor-proxy announces a sensor that was plugged in.
        self.sensor.UpdateProperties(SENSOR, {"HasAmbientLight": dbus.Boolean(True)})

    def stop_sensor(self):
        self.sensor_process.terminate()
        self.sensor_process.wait()
        self.sensor = None

    def set_light(self, lux, kelvin):
        self.sensor.UpdateProperties(SENSOR, {
            "LightLevel": dbus.Double(lux),
            "ColorTemperature": dbus.Double(kelvin),
        })

    def calls(self, method):
        return len([call for call in self.sensor.GetCalls() if call[1] == method])

    def start_service(self):
        self.service = self.spawn([SERVICE, "run", "--verbose"])
        return self.service

    def cli(self, *arguments):
        return subprocess.run([SERVICE, *arguments], env=self.env, check=True,
                              capture_output=True, text=True).stdout

    def requests(self):
        with open(self.compositor_log) as file:
            return file.read().split("\n")[:-1]

    def temperatures(self):
        return [int(line.split()[1]) for line in self.requests() if line.startswith("set ")]

    def last_request(self):
        requests = [line for line in self.requests()
                    if line.startswith("set ") or line == "unset"]
        return requests[-1] if requests else None

    def status(self):
        path = os.path.join(self.env["XDG_RUNTIME_DIR"], "aurora-dde-whitepoint", "status")
        try:
            with open(path) as file:
                return dict(line.split("=", 1) for line in file.read().split("\n") if line)
        except FileNotFoundError:
            return {}

    def close(self):
        for process in reversed(self.processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(5)
                except subprocess.TimeoutExpired:
                    process.kill()
        self.bus.close()
        shutil.rmtree(self.dir, ignore_errors=True)


class ServiceTest(unittest.TestCase):
    def world(self, **kwargs):
        world = World(**kwargs)
        self.addCleanup(world.close)
        return world

    def test_follows_the_light_and_composes_cleanly(self):
        """Warm light, then darkness, then the switch, then the end."""
        world = self.world(lux=300.0, kelvin=3000.0)
        world.start_service()

        # Warm room light: the sensor is claimed once and the white point
        # fades to the warm limit in about 2 s, in small monotonic steps.
        wait_for(lambda: world.temperatures()[-1:] == [WARMEST], 6, "the warm limit")
        self.assertEqual(world.calls("ClaimLight"), 1)
        fade = world.temperatures()
        self.assertEqual(fade, sorted(fade, reverse=True))
        self.assertGreater(len(fade), 20)
        self.assertLess(max(abs(a - b) for a, b in zip(fade, fade[1:])), 120)
        self.assertLess(fade[0], 6600)
        wait_for(lambda: world.status().get("compositor") == "applied", 2, "the status")
        status = world.status()
        self.assertEqual(status["sensor"], "ok")
        self.assertEqual(status["sensor_claimed"], "true")
        self.assertEqual(status["ambient_kelvin"], "3000")
        self.assertEqual(status["policy_kelvin"], "5000")
        self.assertEqual(status["white_point_kelvin"], str(WARMEST))

        # A settled white point sends nothing.
        count = len(world.requests())
        time.sleep(1.5)
        self.assertEqual(len(world.requests()), count)

        # Darkness (2 lux): no adaptation. The 10 s median filter has to tip
        # over first, then the white point is removed with the slow fade.
        world.set_light(2.0, 3000.0)
        wait_for(lambda: world.last_request() == "unset", 14, "neutral in the dark")
        fade = world.temperatures()[len(fade):]
        self.assertEqual(fade, sorted(fade))
        self.assertEqual(world.calls("ReleaseLight"), 0)

        # Light again, then the user switches the feature off: back to
        # neutral within the 2 s toggle fade, and the sensor is let go.
        world.set_light(300.0, 3000.0)
        wait_for(lambda: world.temperatures()[-1:] == [WARMEST]
                 and world.last_request() != "unset", 14, "the warm limit again")
        self.assertIn("disabled", world.cli("disable"))
        started = time.monotonic()
        wait_for(lambda: world.last_request() == "unset", 4, "neutral after disable")
        self.assertLess(time.monotonic() - started, 3.5)
        wait_for(lambda: world.calls("ReleaseLight") == 1, 2, "the sensor release")
        self.assertIn("setting: disabled", world.cli("status"))
        count = len(world.requests())
        time.sleep(1.5)
        self.assertEqual(len(world.requests()), count)
        self.assertEqual(world.status()["sensor_claimed"], "false")

        # And on again.
        self.assertIn("enabled", world.cli("enable"))
        wait_for(lambda: world.calls("ClaimLight") == 2, 2, "the second claim")
        wait_for(lambda: world.last_request() == "set %d" % WARMEST, 6, "the warm limit")

        # Stopping the service removes the white point and the claim.
        world.service.send_signal(signal.SIGTERM)
        self.assertEqual(world.service.wait(5), 0)
        wait_for(lambda: world.requests()[-2:] == ["unset", "destroyed"], 2, "the clean-up")
        self.assertEqual(world.calls("ReleaseLight"), 2)
        self.assertEqual(world.status(), {})
        self.assertIn("service: not running", world.cli("status"))

    def test_off_until_the_user_turns_it_on(self):
        """Without a setting the service is idle under warm light."""
        world = self.world(lux=300.0, kelvin=3000.0, enabled=False)
        self.assertIn("setting: disabled", world.cli("status"))
        world.start_service()
        wait_for(lambda: world.status().get("sensor_claimed") == "false", 5, "the status")
        time.sleep(2.5)
        self.assertEqual(world.calls("ClaimLight"), 0)
        self.assertEqual(world.temperatures(), [])

        self.assertIn("enabled", world.cli("enable"))
        wait_for(lambda: world.calls("ClaimLight") == 1, 2, "the claim")
        wait_for(lambda: world.last_request() == "set %d" % WARMEST, 6, "the warm limit")
        self.assertIn("setting: enabled", world.cli("status"))

    def test_neutral_light_sets_nothing(self):
        world = self.world(lux=400.0, kelvin=6500.0)
        world.start_service()
        wait_for(lambda: world.status().get("sensor_claimed") == "true", 5, "the claim")
        time.sleep(2.5)
        self.assertEqual(world.temperatures(), [])
        self.assertEqual(world.status()["white_point_kelvin"], "0")

    def test_sensor_without_colour_is_never_claimed(self):
        world = self.world(colour_channel=False)
        world.start_service()
        wait_for(lambda: world.status().get("sensor") == "no-colour-channel", 5, "the status")
        time.sleep(1.5)
        self.assertEqual(world.calls("ClaimLight"), 0)
        self.assertEqual(world.temperatures(), [])

    def test_compositor_without_the_protocol(self):
        world = self.world(compositor_args=["--no-global"])
        world.start_service()
        wait_for(lambda: world.status().get("compositor") == "no-white-point-protocol", 5,
                 "the status")
        time.sleep(1.5)
        self.assertEqual(world.calls("ClaimLight"), 0)
        self.assertIsNone(world.service.poll())

    def test_output_that_cannot_show_it(self):
        world = self.world(compositor_args=["--unsupported"])
        world.start_service()
        wait_for(lambda: world.status().get("compositor") == "unsupported", 5, "the status")
        self.assertIsNone(world.service.poll())

    def test_no_compositor_is_not_a_failure(self):
        world = self.world()
        world.env["WAYLAND_DISPLAY"] = "nothing-here"
        self.assertEqual(world.start_service().wait(5), 0)
        self.assertEqual(world.calls("ClaimLight"), 0)

    def test_losing_the_compositor_is_a_failure(self):
        world = self.world()
        world.start_service()
        wait_for(lambda: world.temperatures(), 5, "a white point")
        world.compositor.kill()
        self.assertEqual(world.service.wait(5), 1)

    def test_sensor_service_comes_late_and_restarts(self):
        world = self.world(sensor=False)
        world.start_service()
        wait_for(lambda: world.status().get("sensor") == "no-iio-sensor-proxy", 5, "the status")
        world.start_sensor(300.0, 3000.0)
        wait_for(lambda: world.temperatures()[-1:] == [WARMEST], 8, "the warm limit")
        self.assertEqual(world.calls("ClaimLight"), 1)

        # The claim dies with iio-sensor-proxy; the white point fades out and
        # comes back with a new claim when the service does.
        world.stop_sensor()
        wait_for(lambda: world.last_request() == "unset", 5, "neutral without a sensor")
        world.start_sensor(300.0, 3000.0)
        wait_for(lambda: world.last_request() == "set %d" % WARMEST, 8, "the warm limit again")
        self.assertEqual(world.calls("ClaimLight"), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
