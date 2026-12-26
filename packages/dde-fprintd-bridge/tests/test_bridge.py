#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tests for dde-fprintd-bridge against mock fprintd and polkit services.
#
# Everything runs on a private bus started here: the bridge is launched
# with --bus pointing at it, python-dbusmock provides net.reactivated.Fprint
# (the template shipped in the fprintd sources) and org.freedesktop.PolicyKit1.
# No real fingerprint reader, system bus or root privilege is involved.
# The tests that need a second user are skipped unless run as root (they
# switch to "nobody" with setpriv).

import json
import os
import pwd
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

import dbus
import dbusmock
from dbusmock import MOCK_IFACE
from dbusmock.testcase import BusType, SpawnedMock

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BRIDGE = os.environ.get("BRIDGE", os.path.join(HERE, "..",
                                               "dde-fprintd-bridge"))
FPRINTD_TEMPLATE = os.path.join(HERE, "dbusmock-templates", "fprintd.py")

BUS_NAME = "org.deepin.dde.Authenticate1"
ROOT_PATH = "/org/deepin/dde/Authenticate1"
FP_PATH = ROOT_PATH + "/Fingerprint"
FP_IFACE = BUS_NAME + ".Fingerprint"
CHARA_PATH = ROOT_PATH + "/CharaManger"
CHARA_IFACE = BUS_NAME + ".CharaManger"
PROPS_IFACE = "org.freedesktop.DBus.Properties"
DEVICE_IFACE = "net.reactivated.Fprint.Device"
DEVICE_MOCK_IFACE = "net.reactivated.Fprint.Device.Mock"
POLKIT_IFACE = "org.freedesktop.PolicyKit1.Authority"

ACTION_ENROLL = "net.reactivated.fprint.device.enroll"
ACTION_VERIFY = "net.reactivated.fprint.device.verify"

ACCESS_DENIED = "org.freedesktop.DBus.Error.AccessDenied"
INVALID_ARGS = "org.freedesktop.DBus.Error.InvalidArgs"
NOT_SUPPORTED = "org.freedesktop.DBus.Error.NotSupported"
IN_USE = "net.reactivated.Fprint.Error.AlreadyInUse"

ET_COMPLETED, ET_FAILED, ET_STAGE_PASS, ET_RETRY, ET_DISCONNECT = range(5)

DEVICE_NAME = "Mock fingerprint sensor"
TOUCH_ID_NAME = "Apple secure enclave fingerprint sensor"
ME = pwd.getpwuid(os.getuid()).pw_name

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

# The fprintd template predates DeleteEnrolledFinger (fprintd 1.94).
DELETE_ENROLLED_FINGER = """
if not self.claimed_user:
    raise dbus.exceptions.DBusException(
        'Device was not claimed before use',
        name='net.reactivated.Fprint.Error.ClaimDevice')
left = [f for f in self.fingers.get(self.claimed_user, []) if f != args[0]]
if len(left) == len(self.fingers.get(self.claimed_user, [])):
    raise dbus.exceptions.DBusException(
        'Fingerprint not enrolled',
        name='net.reactivated.Fprint.Error.NoEnrolledPrints')
self.fingers[self.claimed_user] = left
"""

# The template does not remember what is being enrolled.  With these two the
# finger that ends up in fprintd is the one the bridge asked for, instead of
# one named by the test; like the real fprintd, a print already stored for
# that finger is replaced without a word (counted in "replaced").
ENROLL_START = """
if not self.claimed_user:
    raise dbus.exceptions.DBusException(
        'Device was not claimed before use',
        name='net.reactivated.Fprint.Error.ClaimDevice')
if self.action:
    raise dbus.exceptions.DBusException(
        'Action already in progress',
        name='net.reactivated.Fprint.Error.AlreadyInUse')
self.action = 'enroll'
self.enrolling_finger = str(args[0])
"""
COMPLETE_ENROLL = """
stored = [str(f) for f in self.fingers.get(self.claimed_user, [])]
self.replaced = getattr(self, 'replaced', 0) + stored.count(self.enrolling_finger)
if self.enrolling_finger not in stored:
    stored.append(self.enrolling_finger)
self.fingers[self.claimed_user] = stored
self.EmitSignal('net.reactivated.Fprint.Device', 'EnrollStatus', 'sb',
                ['enroll-completed', True])
ret = self.replaced
"""

ALL_FINGERS = [
    "left-thumb", "left-index-finger", "left-middle-finger",
    "left-ring-finger", "left-little-finger", "right-thumb",
    "right-index-finger", "right-middle-finger", "right-ring-finger",
    "right-little-finger"]


class DBusError(Exception):
    def __init__(self, err):
        super().__init__(err.message)
        self.name = Gio.DBusError.get_remote_error(err)


class Client:
    """One connection to the private bus, as a Control Center would have."""

    def __init__(self, address):
        self.conn = Gio.DBusConnection.new_for_address_sync(
            address,
            Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT
            | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
        self.statuses = []
        self.props_changed = []
        self.conn.signal_subscribe(
            BUS_NAME, FP_IFACE, "EnrollStatus", FP_PATH, None,
            Gio.DBusSignalFlags.NONE,
            lambda *a: self.statuses.append(a[5].unpack()))
        self.conn.signal_subscribe(
            BUS_NAME, PROPS_IFACE, "PropertiesChanged", FP_PATH, None,
            Gio.DBusSignalFlags.NONE,
            lambda *a: self.props_changed.append(a[5].unpack()))

    @property
    def unique_name(self):
        return self.conn.get_unique_name()

    def call(self, method, signature=None, *args, path=FP_PATH,
             iface=FP_IFACE, timeout=10000):
        params = GLib.Variant(signature, args) if signature else None
        try:
            reply = self.conn.call_sync(BUS_NAME, path, iface, method, params,
                                        None, Gio.DBusCallFlags.NONE, timeout,
                                        None)
        except GLib.Error as err:
            if Gio.DBusError.is_remote_error(err):
                raise DBusError(err) from None
            raise
        result = reply.unpack()
        return result[0] if len(result) == 1 else result

    def call_async(self, method, signature, *args):
        """Start a call; returns a list that receives ("ok"|"error", value)."""
        outcome = []

        def on_reply(conn, result):
            try:
                outcome.append(("ok", conn.call_finish(result).unpack()))
            except GLib.Error as err:
                outcome.append(("error", Gio.DBusError.get_remote_error(err)))

        self.conn.call(BUS_NAME, FP_PATH, FP_IFACE, method,
                       GLib.Variant(signature, args), None,
                       Gio.DBusCallFlags.NONE, 60000, None, on_reply)
        return outcome

    def get(self, prop, path=FP_PATH, iface=FP_IFACE):
        return self.call("Get", "(ss)", iface, prop, path=path,
                         iface=PROPS_IFACE)

    def close(self):
        self.conn.close_sync(None)


def pump(condition=None, timeout=5.0):
    """Run the main context until condition() holds; False on timeout."""
    context = GLib.MainContext.default()
    deadline = time.monotonic() + timeout
    while True:
        while context.pending():
            context.iteration(False)
        if condition is not None and condition():
            return True
        if time.monotonic() >= deadline:
            return condition is None
        time.sleep(0.01)


class BridgeTestCase(unittest.TestCase):
    bridge_path = BRIDGE
    bridge_args = ["--idle-timeout", "0"]
    with_device = True
    device_name = DEVICE_NAME
    allowed_actions = [ACTION_ENROLL, ACTION_VERIFY]

    @classmethod
    def setUpClass(cls):
        cls.bus_dir = tempfile.mkdtemp(prefix="bridge-test-bus-")
        os.chmod(cls.bus_dir, 0o755)
        socket = os.path.join(cls.bus_dir, "bus")
        config = os.path.join(cls.bus_dir, "bus.conf")
        with open(config, "w", encoding="utf-8") as stream:
            stream.write(BUS_CONFIG.format(socket=socket))
        cls.bus_daemon = subprocess.Popen(
            ["dbus-daemon", "--config-file=" + config, "--print-pid=1"],
            stdout=subprocess.PIPE)
        cls.bus_daemon.stdout.readline()
        cls.bus_daemon.stdout.close()
        cls.address = "unix:path=" + socket
        os.environ["DBUS_SYSTEM_BUS_ADDRESS"] = cls.address

    @classmethod
    def tearDownClass(cls):
        cls.bus_daemon.terminate()
        cls.bus_daemon.wait()
        shutil.rmtree(cls.bus_dir, ignore_errors=True)

    def setUp(self):
        self.state_dir = tempfile.mkdtemp(prefix="bridge-test-state-")
        self.bridge = None
        self.bridge_log = None
        self.clients = []

        self.polkit = SpawnedMock.spawn_with_template(
            "polkitd", {}, BusType.SYSTEM, stdout=subprocess.DEVNULL)
        self.polkit_mock = dbus.Interface(self.polkit.obj, MOCK_IFACE)
        self.polkit_mock.SetAllowed(self.allowed_actions)

        self.fprintd = SpawnedMock.spawn_with_template(
            FPRINTD_TEMPLATE, {}, BusType.SYSTEM, stdout=subprocess.DEVNULL)
        self.device = None
        self.device_mock = None
        if self.with_device:
            self.add_device()

        self.start_bridge()
        self.client = self.new_client()

    def tearDown(self):
        for client in self.clients:
            try:
                client.close()
            except GLib.Error:
                pass
        self.stop_bridge()
        self.fprintd.terminate()
        self.polkit.terminate()
        shutil.rmtree(self.state_dir, ignore_errors=True)
        if self.bridge_log:
            result = getattr(self._outcome, "result", None)
            failed = any(test is self for test, _trace in
                         getattr(result, "failures", [])
                         + getattr(result, "errors", []))
            if failed or os.environ.get("BRIDGE_TEST_VERBOSE"):
                sys.stderr.write("\n--- bridge log (%s) ---\n%s\n"
                                 % (self.id(), self.read_log()))
            os.unlink(self.bridge_log)

    # -- helpers -----------------------------------------------------------

    def add_device(self, stages=5):
        path = self.fprintd.obj.AddDevice(
            self.device_name, stages, "press", False,
            dbus_interface="net.reactivated.Fprint.Manager.Mock")
        bus = BusType.SYSTEM.get_connection()
        self.device = dbus.Interface(bus.get_object(
            "net.reactivated.Fprint", path), DEVICE_IFACE)
        self.device_mock = dbus.Interface(self.device, DEVICE_MOCK_IFACE)
        dbus.Interface(self.device, MOCK_IFACE).AddMethod(
            DEVICE_IFACE, "DeleteEnrolledFinger", "s", "",
            DELETE_ENROLLED_FINGER)
        dbus.Interface(self.device, MOCK_IFACE).AddMethod(
            DEVICE_IFACE, "EnrollStart", "s", "", ENROLL_START)
        dbus.Interface(self.device, MOCK_IFACE).AddMethod(
            DEVICE_MOCK_IFACE, "CompleteEnroll", "", "i", COMPLETE_ENROLL)
        self.device_path = str(path)

    def start_bridge(self, extra_args=()):
        fd, self.bridge_log = tempfile.mkstemp(prefix="bridge-test-log-")
        self.bridge = subprocess.Popen(
            [sys.executable, "-I", self.bridge_path, "--bus", self.address,
             "--state-dir", self.state_dir, "--debug",
             *self.bridge_args, *extra_args],
            stdout=fd, stderr=fd)
        os.close(fd)
        bus = BusType.SYSTEM.get_connection()
        deadline = time.monotonic() + 10
        while not bus.name_has_owner(BUS_NAME):
            self.assertIsNone(self.bridge.poll(), self.read_log())
            self.assertLess(time.monotonic(), deadline, "bridge not ready")
            time.sleep(0.02)

    def stop_bridge(self):
        if self.bridge is not None:
            if self.bridge.poll() is None:
                self.bridge.terminate()
            try:
                self.bridge.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.bridge.kill()
                self.bridge.wait()
                self.fail("bridge did not stop on SIGTERM")
            self.bridge = None

    def read_log(self):
        with open(self.bridge_log, encoding="utf-8", errors="replace") as log:
            return log.read()

    def new_client(self):
        client = Client(self.address)
        self.clients.append(client)
        return client

    def assert_error(self, name, func, *args, **kwargs):
        with self.assertRaises(DBusError) as caught:
            func(*args, **kwargs)
        self.assertEqual(caught.exception.name, name, str(caught.exception))

    def device_is_claimed(self):
        """Probe the mock: a claim only succeeds on an unclaimed device."""
        try:
            self.device.Claim("probe")
        except dbus.exceptions.DBusException as err:
            self.assertEqual(err.get_dbus_name(), IN_USE)
            return True
        self.device.Release()
        return False

    def wait_released(self):
        deadline = time.monotonic() + 5
        while self.device_is_claimed():
            self.assertLess(time.monotonic(), deadline, "device still claimed")
            pump(timeout=0.05)

    def emit(self, result, done=False):
        self.device_mock.EmitEnrollStatus(result, done)

    def wait_statuses(self, count, client=None):
        client = client or self.client
        self.assertTrue(pump(lambda: len(client.statuses) >= count),
                        "expected %d statuses, got %r"
                        % (count, client.statuses))
        return client.statuses

    def complete_enroll(self):
        """Finish the running enrollment as fprintd would; nothing that was
        enrolled before may get lost."""
        self.assertEqual(self.device_mock.CompleteEnroll(), 0,
                         "an enrolled fingerprint was replaced")

    def stored_fingers(self):
        return sorted(str(f) for f in self.device.ListEnrolledFingers(ME))

    def stored_names(self):
        with open(os.path.join(self.state_dir, ME + ".json"),
                  encoding="utf-8") as stream:
            return json.load(stream)["labels"]

    def enroll_to_completion(self, name, slot_list):
        """Enroll `name`; slot_list is what fprintd holds afterwards."""
        self.client.statuses.clear()
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", name)
        self.emit("enroll-stage-passed")
        # Real fprintd has stored the print when it reports completion.
        self.device_mock.SetEnrolledFingers(ME, slot_list)
        self.emit("enroll-completed", True)
        statuses = self.wait_statuses(2)
        self.assertEqual(statuses[-1], (ME, ET_COMPLETED, ""))
        self.wait_released()


class TestContract(BridgeTestCase):
    def test_properties(self):
        self.assertEqual(self.client.get("DefaultDevice"), DEVICE_NAME)
        self.assertEqual(
            self.client.get("DriverInfo", CHARA_PATH, CHARA_IFACE), "[]")
        self.assertEqual(
            self.client.get("FrameworkState", ROOT_PATH, BUS_NAME), 0)
        self.assertEqual(
            self.client.call("GetAll", "(s)", FP_IFACE, iface=PROPS_IFACE),
            {"DefaultDevice": DEVICE_NAME})

    def test_introspection(self):
        xml = self.client.call("Introspect", path=FP_PATH,
                               iface="org.freedesktop.DBus.Introspectable")
        for member in ("Claim", "Enroll", "StopEnroll", "ListFingers",
                       "EnrollFinger", "ListFreeFingers",
                       "ListEnrolledFingers",
                       "DeleteFinger", "RenameFinger", "EnrollStatus",
                       "Touch", "DefaultDevice"):
            self.assertIn('name="%s"' % member, xml)

    def test_face_and_iris_unavailable(self):
        self.assertEqual(self.client.call(
            "List", "(si)", "any", 4, path=CHARA_PATH, iface=CHARA_IFACE), "")
        self.client.call("EnrollStop", path=CHARA_PATH, iface=CHARA_IFACE)
        self.assert_error(NOT_SUPPORTED, self.client.call, "EnrollStart",
                          "(sis)", "any", 4, "face", path=CHARA_PATH,
                          iface=CHARA_IFACE)
        self.assert_error(NOT_SUPPORTED, self.client.call, "Delete", "(is)",
                          4, "face", path=CHARA_PATH, iface=CHARA_IFACE)

    def test_reset_limits_is_accepted(self):
        self.client.call("ResetLimits", "(s)", ME, path=ROOT_PATH,
                         iface=BUS_NAME)

    def test_verify_is_not_offered(self):
        self.assert_error("org.freedesktop.DBus.Error.UnknownMethod",
                          self.client.call, "Verify", "(s)", "any")


class TestNoDevice(BridgeTestCase):
    with_device = False

    def test_no_device(self):
        self.assertEqual(self.client.get("DefaultDevice"), "")
        self.assertEqual(self.client.call("ListFingers", "(s)", ME), [])
        self.assertEqual(self.client.call("ListEnrolledFingers", "(s)", ME),
                         {})
        self.assert_error("net.reactivated.Fprint.Error.NoSuchDevice",
                          self.client.call, "Claim", "(sb)", ME, True)
        # Not an empty list, which would mean that all are enrolled.
        self.assert_error("net.reactivated.Fprint.Error.NoSuchDevice",
                          self.client.call, "ListFreeFingers", "(s)", ME)
        self.assert_error("net.reactivated.Fprint.Error.NoSuchDevice",
                          self.client.call, "GetMaxFingers")

    def test_touch_id_appears(self):
        self.device_name = TOUCH_ID_NAME
        self.add_device()
        self.assertEqual(self.client.call("GetMaxFingers"), 3)

    def test_device_appears(self):
        self.assertEqual(self.client.get("DefaultDevice"), "")
        self.add_device()
        # Any request makes the bridge look again; the change is signalled.
        self.client.call("ListFingers", "(s)", ME)
        self.assertTrue(pump(lambda: self.client.props_changed))
        self.assertEqual(self.client.props_changed[-1][1],
                         {"DefaultDevice": DEVICE_NAME})
        self.assertEqual(self.client.get("DefaultDevice"), DEVICE_NAME)


class TestList(BridgeTestCase):
    def test_empty(self):
        self.assertEqual(self.client.call("ListFingers", "(s)", ME), [])
        self.assertEqual(self.client.call("ListFingers", "(s)", ""), [])

    def test_fingers_enrolled_elsewhere(self):
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb",
                                                 "right-index-finger"])
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["right-index-finger", "left-thumb"])

    def test_max_fingers(self):
        self.assertEqual(self.client.call("GetMaxFingers"), 10)

    def test_listing_does_not_claim(self):
        self.client.call("ListFingers", "(s)", ME)
        self.assertFalse(self.device_is_claimed())


class TestEnroll(BridgeTestCase):
    def test_complete_sequence(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.assertTrue(self.device_is_claimed())
        self.client.call("Enroll", "(s)", "Fingerprint1")

        self.emit("enroll-stage-passed")
        self.emit("enroll-retry-scan")
        self.emit("enroll-stage-passed")
        self.emit("enroll-stage-passed")
        self.emit("enroll-stage-passed")
        self.device_mock.SetEnrolledFingers(ME, ["right-index-finger"])
        self.emit("enroll-completed", True)

        statuses = self.wait_statuses(6)
        self.assertEqual([code for _id, code, _msg in statuses],
                         [ET_STAGE_PASS, ET_RETRY, ET_STAGE_PASS,
                          ET_STAGE_PASS, ET_STAGE_PASS, ET_COMPLETED])
        self.assertEqual([json.loads(msg)["progress"]
                          for _id, code, msg in statuses
                          if code == ET_STAGE_PASS], [20, 40, 60, 80])
        self.assertEqual(json.loads(statuses[1][2]), {"subcode": 8})
        self.assertEqual(statuses[-1], (ME, ET_COMPLETED, ""))

        # The bridge stops and releases on its own; the name is listed.
        self.wait_released()
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["Fingerprint1"])
        # What the Control Center still sends afterwards is harmless.
        self.client.call("StopEnroll")
        self.client.call("Claim", "(sb)", ME, False)
        self.assertEqual(len(self.client.statuses), 6)

    def test_progress_never_reaches_100_before_completion(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")
        for _ in range(7):   # more stages than the device announced
            self.emit("enroll-stage-passed")
        statuses = self.wait_statuses(7)
        self.assertEqual([json.loads(msg)["progress"]
                          for _id, _code, msg in statuses],
                         [20, 40, 60, 80, 99, 99, 99])

    def test_second_fingerprint_uses_a_free_slot(self):
        self.enroll_to_completion("Fingerprint1", ["right-index-finger"])
        self.client.call("Claim", "(sb)", ME, True)
        # A name in use is refused instead of overwriting a print.
        self.assert_error(INVALID_ARGS, self.client.call, "Enroll", "(s)",
                          "Fingerprint1")
        self.client.call("Enroll", "(s)", "Fingerprint2")
        self.device_mock.SetEnrolledFingers(
            ME, ["right-index-finger", "left-index-finger"])
        self.emit("enroll-completed", True)
        self.wait_released()
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["Fingerprint1", "Fingerprint2"])
        with open(os.path.join(self.state_dir, ME + ".json"),
                  encoding="utf-8") as stream:
            self.assertEqual(json.load(stream)["labels"],
                             {"right-index-finger": "Fingerprint1",
                              "left-index-finger": "Fingerprint2"})

    def test_all_slots_used(self):
        self.device_mock.SetEnrolledFingers(ME, ALL_FINGERS)
        self.client.call("Claim", "(sb)", ME, True)
        self.assert_error("org.freedesktop.DBus.Error.LimitsExceeded",
                          self.client.call, "Enroll", "(s)", "Fingerprint1")

    def test_failure(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")
        self.emit("enroll-stage-passed")
        self.emit("enroll-failed", True)
        statuses = self.wait_statuses(2)
        self.assertEqual(statuses[-1], (ME, ET_FAILED, ""))
        self.wait_released()
        self.assertEqual(self.client.call("ListFingers", "(s)", ME), [])
        self.assertFalse(os.listdir(self.state_dir))
        # Retrying works without restarting anything.
        self.enroll_to_completion("Fingerprint1", ["right-index-finger"])

    def test_status_mapping(self):
        cases = [
            ("enroll-retry-scan", False, ET_RETRY, {"subcode": 8}),
            ("enroll-too-fast", False, ET_RETRY, {"subcode": 1}),
            ("enroll-swipe-too-short", False, ET_RETRY, {"subcode": 5}),
            ("enroll-finger-not-centered", False, ET_RETRY, {"subcode": 6}),
            ("enroll-remove-and-retry", False, ET_RETRY, {"subcode": 7}),
        ]
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")
        for result, done, _code, _msg in cases:
            self.emit(result, done)
        statuses = self.wait_statuses(len(cases))
        for (_id, code, msg), (result, _done, want_code, want_msg) \
                in zip(statuses, cases):
            self.assertEqual((code, json.loads(msg)), (want_code, want_msg),
                             result)

    def test_final_status_mapping(self):
        cases = [
            ("enroll-unknown-error", ET_FAILED, {"subcode": 1}),
            ("enroll-data-full", ET_FAILED, {"subcode": 4}),
            ("enroll-duplicate", ET_FAILED, {"subcode": 2}),
            ("enroll-disconnected", ET_DISCONNECT, None),
            ("enroll-something-new", ET_FAILED, {"subcode": 1}),
        ]
        for result, want_code, want_msg in cases:
            self.client.statuses.clear()
            self.client.call("Claim", "(sb)", ME, True)
            self.client.call("Enroll", "(s)", "Fingerprint1")
            # The template does not know every status of fprintd 1.94.
            dbus.Interface(self.device, MOCK_IFACE).EmitSignal(
                DEVICE_IFACE, "EnrollStatus", "sb", [result, True])
            (_id, code, msg), = self.wait_statuses(1)
            self.assertEqual(code, want_code, result)
            self.assertEqual(json.loads(msg) if msg else None, want_msg,
                             result)
            self.wait_released()

    def test_cancel(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")
        self.emit("enroll-stage-passed")
        self.wait_statuses(1)
        self.client.call("StopEnroll")
        statuses = self.wait_statuses(2)
        self.assertEqual(statuses[-1], (ME, ET_DISCONNECT, ""))
        self.assertFalse(self.device_is_claimed())
        # fprintd was told to stop: a new enrollment can start.
        self.device.Claim("probe")
        self.device.EnrollStart("left-thumb")
        self.device.Release()
        self.assertEqual(self.client.call("ListFingers", "(s)", ME), [])
        # The claim is gone with the enrollment.
        self.assert_error(ACCESS_DENIED, self.client.call, "Enroll", "(s)",
                          "Fingerprint1")
        self.client.call("StopEnroll")
        self.assertEqual(len(self.client.statuses), 2)

    def test_stop_without_enrollment_keeps_the_claim(self):
        self.client.call("StopEnroll")
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("StopEnroll")
        self.assertTrue(self.device_is_claimed())
        self.assertEqual(self.client.statuses, [])

    def test_claim_is_idempotent_and_released(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Claim", "(sb)", ME, True)
        self.assertTrue(self.device_is_claimed())
        self.client.call("Claim", "(sb)", ME, False)
        self.assertFalse(self.device_is_claimed())
        self.client.call("Claim", "(sb)", ME, False)

    def test_requires_claim(self):
        self.assert_error(ACCESS_DENIED, self.client.call, "Enroll", "(s)",
                          "Fingerprint1")
        self.assertFalse(self.device_is_claimed())

    def test_bad_names(self):
        self.client.call("Claim", "(sb)", ME, True)
        for name in ("", "x" * 65, "bad\nname", "bad\x1bname"):
            self.assert_error(INVALID_ARGS, self.client.call, "Enroll", "(s)",
                              name)

    def test_reader_busy(self):
        self.device_mock.SetClaimed("someone")
        self.assert_error(IN_USE, self.client.call, "Claim", "(sb)", ME, True)
        self.device_mock.SetClaimed("")
        self.client.call("Claim", "(sb)", ME, True)

    def test_forged_status_is_ignored(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")
        forger = self.new_client()
        forger.conn.emit_signal(None, self.device_path, DEVICE_IFACE,
                                "EnrollStatus",
                                GLib.Variant("(sb)", ("enroll-completed",
                                                      True)))
        self.emit("enroll-stage-passed")
        statuses = self.wait_statuses(1)
        self.assertEqual(statuses[0][1], ET_STAGE_PASS)
        self.assertTrue(self.device_is_claimed())
        self.assertFalse(os.listdir(self.state_dir))


class TestChooseFinger(BridgeTestCase):
    def enroll_finger(self, finger, name):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("EnrollFinger", "(ss)", finger, name)
        self.complete_enroll()
        self.wait_released()

    def free(self):
        return self.client.call("ListFreeFingers", "(s)", ME)

    def test_all_free_without_fingerprints(self):
        self.assertEqual(sorted(self.free()), sorted(ALL_FINGERS))
        self.assertEqual(self.client.call("ListFreeFingers", "(s)", ""),
                         self.free())
        # Asking does not reserve the reader.
        self.assertFalse(self.device_is_claimed())

    def test_every_finger_can_be_chosen(self):
        for index, finger in enumerate(ALL_FINGERS, 1):
            self.assertIn(finger, self.free())
            self.enroll_finger(finger, "Fingerprint%d" % index)
            self.assertEqual(self.stored_fingers(),
                             sorted(ALL_FINGERS[:index]))
            self.assertNotIn(finger, self.free())
        self.assertEqual(self.free(), [])
        self.assertEqual(self.stored_names(),
                         {finger: "Fingerprint%d" % index for index, finger
                          in enumerate(ALL_FINGERS, 1)})
        self.client.call("Claim", "(sb)", ME, True)
        self.assert_error("org.freedesktop.DBus.Error.LimitsExceeded",
                          self.client.call, "EnrollFinger", "(ss)",
                          "left-thumb", "Another")

    def test_which_finger_a_name_belongs_to(self):
        def enrolled():
            return self.client.call("ListEnrolledFingers", "(s)", ME)

        self.assertEqual(enrolled(), {})
        self.enroll_finger("left-thumb", "Fingerprint1")
        # One enrolled elsewhere goes by its fprintd name, as in ListFingers.
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb",
                                                 "right-index-finger"])
        self.assertEqual(enrolled(),
                         {"left-thumb": "Fingerprint1",
                          "right-index-finger": "right-index-finger"})
        self.client.call("RenameFinger", "(sss)", ME, "Fingerprint1",
                         "Polegar")
        self.assertEqual(enrolled(),
                         {"left-thumb": "Polegar",
                          "right-index-finger": "right-index-finger"})
        self.assertEqual(sorted(enrolled().values()),
                         sorted(self.client.call("ListFingers", "(s)", ME)))
        self.assertFalse(self.device_is_claimed())

    def test_used_finger_is_refused(self):
        # One enrolled through the bridge, one with fprintd-enroll.
        self.enroll_finger("left-thumb", "Fingerprint1")
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb",
                                                 "right-index-finger"])
        self.assertEqual(sorted(self.free()),
                         sorted(set(ALL_FINGERS)
                                - {"left-thumb", "right-index-finger"}))
        self.client.call("Claim", "(sb)", ME, True)
        for finger in ("left-thumb", "right-index-finger"):
            self.assert_error(INVALID_ARGS, self.client.call, "EnrollFinger",
                              "(ss)", finger, "Fingerprint2")
        # fprintd was not told to enroll, and the claim is still good for
        # another choice.
        self.client.call("EnrollFinger", "(ss)", "right-thumb",
                         "Fingerprint2")
        self.complete_enroll()
        self.wait_released()
        self.assertEqual(self.stored_fingers(),
                         ["left-thumb", "right-index-finger", "right-thumb"])
        self.assertEqual(self.stored_names(), {"left-thumb": "Fingerprint1",
                                               "right-thumb": "Fingerprint2"})

    def test_finger_enrolled_after_listing_is_refused(self):
        self.assertIn("left-thumb", self.free())
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        self.client.call("Claim", "(sb)", ME, True)
        self.assert_error(INVALID_ARGS, self.client.call, "EnrollFinger",
                          "(ss)", "left-thumb", "Fingerprint1")

    def test_unknown_fingers_are_refused(self):
        self.client.call("Claim", "(sb)", ME, True)
        for finger in ("", "any", "Fingerprint1", "left-toe", "LEFT-THUMB"):
            self.assert_error(INVALID_ARGS, self.client.call, "EnrollFinger",
                              "(ss)", finger, "Fingerprint1")

    def test_names_are_checked_like_in_enroll(self):
        self.enroll_finger("left-thumb", "Fingerprint1")
        self.client.call("Claim", "(sb)", ME, True)
        for name in ("", "x" * 65, "bad\nname", "Fingerprint1"):
            self.assert_error(INVALID_ARGS, self.client.call, "EnrollFinger",
                              "(ss)", "right-thumb", name)

    def test_old_client_gets_the_first_free_finger(self):
        # Enroll alone, as an unpatched Control Center does it.
        for index, finger in enumerate(
                ("right-index-finger", "left-index-finger", "right-thumb"),
                1):
            self.assertEqual(self.free()[0], finger)
            self.client.call("Claim", "(sb)", ME, True)
            self.client.call("Enroll", "(s)", "Fingerprint%d" % index)
            self.complete_enroll()
            self.wait_released()
            self.assertEqual(self.stored_names()[finger],
                             "Fingerprint%d" % index)
        self.assertEqual(self.stored_fingers(),
                         ["left-index-finger", "right-index-finger",
                          "right-thumb"])

    def test_old_client_skips_chosen_fingers(self):
        self.enroll_finger("right-index-finger", "Fingerprint1")
        self.enroll_finger("left-index-finger", "Fingerprint2")
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint3")
        self.complete_enroll()
        self.wait_released()
        self.assertEqual(self.stored_names()["right-thumb"], "Fingerprint3")

    def test_finger_name_given_to_enroll_is_only_a_name(self):
        # Enroll keeps its meaning even if the name looks like a finger.
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "left-thumb")
        self.complete_enroll()
        self.wait_released()
        self.assertEqual(self.stored_fingers(), ["right-index-finger"])
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["left-thumb"])

    def test_rename_and_delete_free_the_right_finger(self):
        self.enroll_finger("left-thumb", "Fingerprint1")
        self.enroll_finger("right-ring-finger", "Fingerprint2")
        self.client.call("RenameFinger", "(sss)", ME, "Fingerprint1",
                         "Polegar")
        self.assertEqual(self.stored_names(),
                         {"left-thumb": "Polegar",
                          "right-ring-finger": "Fingerprint2"})
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("DeleteFinger", "(ss)", ME, "Polegar")
        self.client.call("Claim", "(sb)", ME, False)
        self.assertEqual(self.stored_fingers(), ["right-ring-finger"])
        self.assertIn("left-thumb", self.free())
        self.enroll_finger("left-thumb", "Fingerprint1")
        self.assertEqual(self.stored_names()["left-thumb"], "Fingerprint1")

    def test_cancel_leaves_the_finger_free(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("EnrollFinger", "(ss)", "left-thumb", "Fingerprint1")
        self.assert_error(IN_USE, self.client.call, "EnrollFinger", "(ss)",
                          "right-thumb", "Fingerprint2")
        self.client.call("StopEnroll")
        self.wait_released()
        self.assertIn("left-thumb", self.free())
        self.assertFalse(os.listdir(self.state_dir))

    def test_requires_the_claim(self):
        self.assert_error(ACCESS_DENIED, self.client.call, "EnrollFinger",
                          "(ss)", "left-thumb", "Fingerprint1")
        self.client.call("Claim", "(sb)", ME, True)
        intruder = self.new_client()
        self.assert_error(ACCESS_DENIED, intruder.call, "EnrollFinger",
                          "(ss)", "left-thumb", "Fingerprint1")

    def test_listing_is_authorized_like_list_fingers(self):
        if os.getuid() != 0:    # root may ask about anybody
            for method in ("ListFreeFingers", "ListEnrolledFingers"):
                self.assert_error(ACCESS_DENIED, self.client.call, method,
                                  "(s)", "someone-else")
        for method in ("ListFreeFingers", "ListEnrolledFingers"):
            self.polkit_mock.SetAllowed([ACTION_ENROLL, ACTION_VERIFY])
            self.polkit_mock.ClearCalls()
            self.client.call(method, "(s)", ME)
            (_stamp, args), = self.polkit_mock.GetMethodCalls(
                "CheckAuthorization")
            self.assertEqual((str(args[0][1]["name"]), str(args[1]),
                              int(args[3])),
                             (self.client.unique_name, ACTION_VERIFY, 0))
            self.polkit_mock.SetAllowed([ACTION_ENROLL])
            self.assert_error(ACCESS_DENIED, self.client.call, method, "(s)",
                              ME)


class TestDeleteAndRename(BridgeTestCase):
    def test_delete(self):
        self.enroll_to_completion("Fingerprint1", ["right-index-finger"])
        self.device_mock.SetEnrolledFingers(ME, ["right-index-finger",
                                                 "left-thumb"])
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["Fingerprint1", "left-thumb"])

        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("DeleteFinger", "(ss)", ME, "Fingerprint1")
        self.client.call("Claim", "(sb)", ME, False)
        self.assertEqual(list(self.device.ListEnrolledFingers(ME)),
                         ["left-thumb"])
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["left-thumb"])
        self.assertFalse(os.listdir(self.state_dir))

        # A fingerprint enrolled elsewhere is deleted by its fprintd name.
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("DeleteFinger", "(ss)", ME, "left-thumb")
        self.assert_error(INVALID_ARGS, self.client.call, "DeleteFinger",
                          "(ss)", ME, "left-thumb")
        self.client.call("Claim", "(sb)", ME, False)
        self.assertEqual(self.client.call("ListFingers", "(s)", ME), [])
        self.assertFalse(self.device_is_claimed())

    def test_delete_requires_claim(self):
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        self.assert_error(ACCESS_DENIED, self.client.call, "DeleteFinger",
                          "(ss)", ME, "left-thumb")
        self.assertEqual(list(self.device.ListEnrolledFingers(ME)),
                         ["left-thumb"])

    def test_rename_persists(self):
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb",
                                                 "right-thumb"])
        self.client.call("RenameFinger", "(sss)", ME, "left-thumb", "Polegar")
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["right-thumb", "Polegar"])
        self.assertFalse(self.device_is_claimed())

        self.assert_error(INVALID_ARGS, self.client.call, "RenameFinger",
                          "(sss)", ME, "right-thumb", "Polegar")
        self.assert_error(INVALID_ARGS, self.client.call, "RenameFinger",
                          "(sss)", ME, "missing", "Other")
        self.assert_error(INVALID_ARGS, self.client.call, "RenameFinger",
                          "(sss)", ME, "Polegar", "")
        # Renaming to the current name is not a conflict.
        self.client.call("RenameFinger", "(sss)", ME, "Polegar", "Polegar")

        self.stop_bridge()
        self.start_bridge()
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["right-thumb", "Polegar"])
        self.client.call("RenameFinger", "(sss)", ME, "Polegar", "Dedão_2")
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["right-thumb", "Dedão_2"])

    def test_stale_names_are_dropped(self):
        # A translated default name of the Control Center, with a space.
        self.enroll_to_completion("Impressão digital 1",
                                  ["right-index-finger"])
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["Impressão digital 1"])
        # Deleted behind our back, e.g. with fprintd-delete...
        self.device_mock.SetEnrolledFingers(ME, dbus.Array([], signature="s"))
        self.assertEqual(self.client.call("ListFingers", "(s)", ME), [])
        # ...so the name is free again and does not stick to the slot.
        self.enroll_to_completion("Fingerprint1", ["right-index-finger"])
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["Fingerprint1"])

    def test_corrupt_name_file(self):
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        with open(os.path.join(self.state_dir, ME + ".json"), "w",
                  encoding="utf-8") as stream:
            stream.write("{ not json")
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["left-thumb"])
        self.client.call("RenameFinger", "(sss)", ME, "left-thumb", "Thumb")
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["Thumb"])

    @unittest.skipUnless(os.getuid() == 0, "needs root")
    def test_delete_all_as_root_for_removed_account(self):
        # What dde-system-daemon does when an account is deleted.
        self.device_mock.SetEnrolledFingers("alice", ["left-thumb"])
        with open(os.path.join(self.state_dir, "alice.json"), "w",
                  encoding="utf-8") as stream:
            json.dump({"version": 1, "labels": {"left-thumb": "A"}}, stream)
        self.assertEqual(self.client.call("ListFingers", "(s)", "alice"),
                         ["A"])
        self.client.call("DeleteAllFingers", "(s)", "alice")
        self.assertEqual(list(self.device.ListEnrolledFingers("alice")), [])
        self.assertFalse(os.listdir(self.state_dir))
        self.assertFalse(self.device_is_claimed())

    def test_delete_all_refused_while_claimed(self):
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        other = self.new_client()
        other.call("Claim", "(sb)", ME, True)
        self.assert_error(IN_USE, self.client.call, "DeleteAllFingers", "(s)",
                          ME)
        self.assertEqual(list(self.device.ListEnrolledFingers(ME)),
                         ["left-thumb"])


class TestAccessControl(BridgeTestCase):
    def polkit_calls(self):
        calls = self.polkit_mock.GetMethodCalls("CheckAuthorization")
        return [(str(args[0][1]["name"]), str(args[1]), int(args[3]))
                for _stamp, args in calls]

    def test_polkit_is_asked_about_the_caller(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.assertEqual(self.polkit_calls(),
                         [(self.client.unique_name, ACTION_ENROLL, 1)])
        self.polkit_mock.ClearCalls()
        self.client.call("ListFingers", "(s)", ME)
        # Listing must not pop up a password prompt.
        self.assertEqual(self.polkit_calls(),
                         [(self.client.unique_name, ACTION_VERIFY, 0)])

    def test_enroll_denied_by_polkit(self):
        self.polkit_mock.SetAllowed([ACTION_VERIFY])
        self.assert_error(ACCESS_DENIED, self.client.call, "Claim", "(sb)",
                          ME, True)
        self.assertFalse(self.device_is_claimed())
        self.assert_error(ACCESS_DENIED, self.client.call, "Enroll", "(s)",
                          "Fingerprint1")
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        self.assert_error(ACCESS_DENIED, self.client.call, "DeleteFinger",
                          "(ss)", ME, "left-thumb")
        self.assert_error(ACCESS_DENIED, self.client.call, "DeleteAllFingers",
                          "(s)", ME)
        self.assertEqual(list(self.device.ListEnrolledFingers(ME)),
                         ["left-thumb"])
        # Listing only needs the verify action.
        self.assertEqual(self.client.call("ListFingers", "(s)", ME),
                         ["left-thumb"])

    def test_list_and_rename_denied_by_polkit(self):
        self.polkit_mock.SetAllowed([ACTION_ENROLL])
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        self.assert_error(ACCESS_DENIED, self.client.call, "ListFingers",
                          "(s)", ME)
        self.assert_error(ACCESS_DENIED, self.client.call, "RenameFinger",
                          "(sss)", ME, "left-thumb", "Thumb")
        self.assertFalse(os.listdir(self.state_dir))

    def test_polkit_unreachable_means_denied(self):
        self.polkit.terminate()
        self.assert_error(ACCESS_DENIED, self.client.call, "Claim", "(sb)",
                          ME, True)
        self.assert_error(ACCESS_DENIED, self.client.call, "ListFingers",
                          "(s)", ME)
        self.assertFalse(self.device_is_claimed())
        # tearDown terminates it again; start a fresh one for that.
        self.polkit = SpawnedMock.spawn_with_template(
            "polkitd", {}, BusType.SYSTEM, stdout=subprocess.DEVNULL)

    def test_claim_for_another_user_is_refused(self):
        self.assert_error(ACCESS_DENIED, self.client.call, "Claim", "(sb)",
                          "someone-else", True)
        self.assert_error(ACCESS_DENIED, self.client.call, "DeleteFinger",
                          "(ss)", "someone-else", "left-thumb")
        self.assert_error(ACCESS_DENIED, self.client.call, "RenameFinger",
                          "(sss)", "someone-else", "left-thumb", "x")
        self.assertFalse(self.device_is_claimed())
        self.assertEqual(self.polkit_calls(), [])

    def test_second_connection_cannot_use_the_claim(self):
        intruder = self.new_client()
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")

        self.assert_error(IN_USE, intruder.call, "Claim", "(sb)", ME, True)
        self.assert_error(ACCESS_DENIED, intruder.call, "Enroll", "(s)", "x")
        self.assert_error(ACCESS_DENIED, intruder.call, "DeleteFinger",
                          "(ss)", ME, "left-thumb")
        # Neither stopping nor releasing touches the other connection's
        # enrollment.
        intruder.call("StopEnroll")
        intruder.call("Claim", "(sb)", ME, False)
        self.assertTrue(self.device_is_claimed())

        self.emit("enroll-stage-passed")
        self.wait_statuses(1)
        pump(timeout=0.3)
        # Progress goes to the claiming connection only.
        self.assertEqual(intruder.statuses, [])
        self.assertEqual(list(self.device.ListEnrolledFingers(ME)),
                         ["left-thumb"])

    def test_claim_ends_when_the_client_disconnects(self):
        other = self.new_client()
        other.call("Claim", "(sb)", ME, True)
        other.call("Enroll", "(s)", "Fingerprint1")
        self.assertTrue(self.device_is_claimed())
        other.close()
        self.wait_released()
        self.client.call("Claim", "(sb)", ME, True)

    def test_pending_authorization_does_not_block_others(self):
        self.polkit_mock.SimulateHangActions([ACTION_ENROLL])
        waiting = self.new_client()
        outcome = waiting.call_async("Claim", "(sb)", ME, True)
        self.assertTrue(pump(lambda: self.polkit_mock.HaveHangingCalls()))
        # A password prompt is open for one client; others are served.
        self.assertEqual(self.client.call("ListFingers", "(s)", ME,
                                          timeout=3000), [])
        self.assertEqual(self.client.get("DefaultDevice"), DEVICE_NAME)
        self.assertEqual(outcome, [])
        self.assertFalse(self.device_is_claimed())
        self.polkit_mock.ReleaseHangingCalls()
        self.assertTrue(pump(lambda: outcome))
        self.assertEqual(outcome[0][0], "ok")
        self.assertTrue(self.device_is_claimed())

    def test_client_gone_during_authorization(self):
        self.polkit_mock.SimulateHangActions([ACTION_ENROLL])
        leaving = self.new_client()
        leaving.call_async("Claim", "(sb)", ME, True)
        self.assertTrue(pump(lambda: self.polkit_mock.HaveHangingCalls()))
        leaving.close()
        self.polkit_mock.ReleaseHangingCalls()
        # Whatever was claimed for the vanished caller is given back.
        pump(timeout=0.5)
        self.wait_released()

    @unittest.skipUnless(os.getuid() == 0 and shutil.which("setpriv"),
                         "needs root and setpriv")
    def test_other_uid(self):
        """An unprivileged user next to root on the same bus."""
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        self.device_mock.SetEnrolledFingers("nobody", ["right-thumb"])
        # The other user may not be able to read this directory, so the
        # helper is handed over as text.
        with open(os.path.join(HERE, "other_user.py"),
                  encoding="utf-8") as stream:
            code = stream.read()
        helper = subprocess.Popen(
            ["setpriv", "--reuid=nobody", "--regid=nobody", "--clear-groups",
             sys.executable, "-I", "-c", code, self.address, ME],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            cwd="/")
        try:
            line = helper.stdout.readline()
            self.assertTrue(line, "the helper printed nothing")
            report = json.loads(line)
            self.assertEqual(report["whoami"], "nobody")
            # It cannot act on root's fingerprints in any way...
            self.assertEqual(report["list_root"], ACCESS_DENIED)
            self.assertEqual(report["claim_root"], ACCESS_DENIED)
            self.assertEqual(report["delete_root"], ACCESS_DENIED)
            self.assertEqual(report["delete_all_root"], ACCESS_DENIED)
            self.assertEqual(report["rename_root"], ACCESS_DENIED)
            self.assertEqual(report["free_root"], ACCESS_DENIED)
            self.assertEqual(report["enrolled_root"], ACCESS_DENIED)
            self.assertEqual(list(self.device.ListEnrolledFingers(ME)),
                             ["left-thumb"])
            # ...but it manages its own, and fprintd was asked for "nobody".
            self.assertEqual(report["list_own"], ["right-thumb"])
            self.assertEqual(sorted(report["free_own"]),
                             sorted(set(ALL_FINGERS) - {"right-thumb"}))
            self.assertEqual(report["claim_own"], "ok")
            self.assertEqual(report["enroll_own"], "ok")
            self.assertTrue(self.device_is_claimed())
            # The mock deletes from whoever it is claimed for: "nobody".
            self.device.DeleteEnrolledFinger("right-thumb")
            self.assertEqual(list(self.device.ListEnrolledFingers("nobody")),
                             [])
            self.assertEqual(list(self.device.ListEnrolledFingers(ME)),
                             ["left-thumb"])

            # Root's Control Center cannot hijack that enrollment either.
            self.assert_error(ACCESS_DENIED, self.client.call, "Enroll",
                              "(s)", "x")
            self.assert_error(ACCESS_DENIED, self.client.call,
                              "EnrollFinger", "(ss)", "left-index-finger",
                              "x")
            self.assert_error(IN_USE, self.client.call, "Claim", "(sb)", ME,
                              True)
            self.emit("enroll-stage-passed")
            pump(timeout=0.3)
            self.assertEqual(self.client.statuses, [])
        finally:
            helper.stdin.close()
            helper.wait(timeout=10)
        self.wait_released()


class TestTimeouts(BridgeTestCase):
    bridge_args = ["--idle-timeout", "0", "--claim-timeout", "2"]

    def test_abandoned_claim_is_released(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")
        self.assertTrue(pump(lambda: self.client.statuses, timeout=8))
        self.assertEqual(self.client.statuses, [(ME, ET_DISCONNECT, "")])
        self.assertFalse(self.device_is_claimed())

    def test_activity_keeps_the_claim(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")
        for _ in range(4):
            time.sleep(1)
            self.emit("enroll-stage-passed")
        self.wait_statuses(4)
        self.assertTrue(self.device_is_claimed())
        self.assertTrue(all(code == ET_STAGE_PASS
                            for _id, code, _msg in self.client.statuses))


class TestLifecycle(BridgeTestCase):
    def test_idle_exit(self):
        self.stop_bridge()
        self.start_bridge(["--idle-timeout", "1"])
        self.assertEqual(self.bridge.wait(timeout=10), 0)
        bus = BusType.SYSTEM.get_connection()
        self.assertFalse(bus.name_has_owner(BUS_NAME))

    def test_no_idle_exit_while_claimed(self):
        self.stop_bridge()
        self.start_bridge(["--idle-timeout", "1"])
        self.client.call("Claim", "(sb)", ME, True)
        time.sleep(3)
        self.assertIsNone(self.bridge.poll())
        self.assertTrue(self.device_is_claimed())
        self.client.call("Claim", "(sb)", ME, False)
        self.assertEqual(self.bridge.wait(timeout=10), 0)

    def test_sigterm_releases_the_reader(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")
        self.bridge.terminate()
        self.assertEqual(self.bridge.wait(timeout=10), 0)
        self.assertFalse(self.device_is_claimed())
        self.assertTrue(pump(lambda: self.client.statuses))
        self.assertEqual(self.client.statuses, [(ME, ET_DISCONNECT, "")])

    def test_sigterm_with_a_pending_authorization(self):
        self.polkit_mock.SimulateHangActions([ACTION_ENROLL])
        outcome = self.client.call_async("Claim", "(sb)", ME, True)
        self.assertTrue(pump(lambda: self.polkit_mock.HaveHangingCalls()))
        self.bridge.terminate()
        # It does not wait for the password prompt forever.
        self.assertEqual(self.bridge.wait(timeout=10), 0)
        self.assertTrue(pump(lambda: outcome))
        self.assertEqual(outcome[0][0], "error")
        self.assertFalse(self.device_is_claimed())

    def test_second_instance_refuses_to_start(self):
        second = subprocess.run(
            [sys.executable, "-I", BRIDGE, "--bus", self.address,
             "--state-dir", self.state_dir],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10,
            check=False)
        self.assertEqual(second.returncode, 1)
        self.assertEqual(self.client.get("DefaultDevice"), DEVICE_NAME)

    def test_fprintd_restart_ends_the_claim(self):
        self.client.call("Claim", "(sb)", ME, True)
        self.client.call("Enroll", "(s)", "Fingerprint1")
        self.fprintd.terminate()
        self.assertTrue(pump(lambda: self.client.statuses))
        self.assertEqual(self.client.statuses, [(ME, ET_DISCONNECT, "")])
        # The reader is still advertised: fprintd is started on demand,
        # and its absence says nothing about the hardware.
        self.assertEqual(self.client.get("DefaultDevice"), DEVICE_NAME)
        pump(timeout=0.5)
        self.assertEqual(self.client.get("DefaultDevice"), DEVICE_NAME)
        self.assertEqual(self.client.props_changed, [])
        self.fprintd = SpawnedMock.spawn_with_template(
            FPRINTD_TEMPLATE, {}, BusType.SYSTEM, stdout=subprocess.DEVNULL)
        self.add_device()
        self.client.call("Claim", "(sb)", ME, True)
        self.assertTrue(self.device_is_claimed())

    @unittest.skipUnless(os.getuid() == 0, "needs root")
    def test_no_polkit_is_refused_for_root(self):
        result = subprocess.run(
            [sys.executable, "-I", BRIDGE, "--bus", self.address,
             "--no-polkit"], stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("refused", result.stderr)


if __name__ == "__main__":
    # PyGObject itself trips a DeprecationWarning on recent Python.
    unittest.main(verbosity=2, warnings="ignore")
