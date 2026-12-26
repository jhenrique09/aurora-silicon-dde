#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Runs the fingerprint classes of dde-control-center (built from its source
# tree by tests/dcc-client) against the bridge, with the same mock fprintd and
# polkit as test_bridge.py.  This checks the D-Bus contract from the side
# of its real consumer: Qt introspection, property reads, signal delivery
# and the call sequences of the Control Center.
#
# Tests are skipped unless these say where things are:
#
#   DCC_CLIENT      dcc-fingerprint-client, from any source tree
#   DCC_CLIENT_NEW  the same from a tree in which the finger can be chosen
#   DCC_DIALOG      dcc-finger-dialog, from such a tree
#   OLD_BRIDGE      dde-fprintd-bridge 0.1.0, which has no EnrollFinger

import os
import queue
import time
import subprocess
import tempfile
import threading
import unittest

import dbus
from dbusmock import MOCK_IFACE

from test_bridge import (ALL_FINGERS, BridgeTestCase, DEVICE_IFACE, ME,
                         TOUCH_ID_NAME, pump)

DCC_CLIENT = os.environ.get("DCC_CLIENT", "")
DCC_CLIENT_NEW = os.environ.get("DCC_CLIENT_NEW", "")
DCC_DIALOG = os.environ.get("DCC_DIALOG", "")
OLD_BRIDGE = os.environ.get("OLD_BRIDGE", "")

# CharaMangerModel::AddInfoState and ::EnrollResult
STAGE_START, STAGE_SUCCESS, STAGE_FAIL, STAGE_PROCESSING = range(4)
ENROLL_CLAIM_FAILED, ENROLL_FAILED, ENROLL_AUTH_SUCCESS = 1, 2, 3
# CharaMangerModel::FingerChoice
CHOICE_UNAVAILABLE, CHOICE_AVAILABLE = 1, 2


def needs(path, variable):
    return unittest.skipUnless(os.access(path, os.X_OK),
                               variable + " is not set to an executable")


class ClientTestCase(BridgeTestCase):
    client_path = None

    def setUp(self):
        super().setUp()
        self.lines = queue.Queue()
        self.seen = []
        self.dcc = None

    def tearDown(self):
        if self.dcc is not None:
            self.dcc.stdin.close()
            self.dcc.wait(timeout=10)
            self.dcc.stdout.close()
            stderr = self.dcc_stderr()
            # Qt reports a signal missing from the introspection data, or a
            # property it cannot read, on stderr.
            self.assertNotIn("No such signal", stderr)
            self.assertNotIn("QDBusAbstractInterface", stderr)
        super().tearDown()

    def dcc_stderr(self):
        self.dcc_err.seek(0)
        return self.dcc_err.read()

    def start_dcc(self):
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen", LC_ALL="C.UTF-8",
                   QT_QUICK_BACKEND="software",
                   DBUS_SESSION_BUS_ADDRESS=self.address,
                   DBUS_SYSTEM_BUS_ADDRESS=self.address)
        self.dcc_err = self.enterContext(tempfile.TemporaryFile("w+"))
        self.dcc = subprocess.Popen(
            [self.client_path], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=self.dcc_err, text=True, env=env)

        def reader():
            for line in self.dcc.stdout:
                self.lines.put(line.rstrip("\n"))

        threading.Thread(target=reader, daemon=True).start()
        return self.expect("ready ")

    def send(self, command):
        self.dcc.stdin.write(command + "\n")
        self.dcc.stdin.flush()

    def expect(self, prefix, timeout=10):
        """Wait for an output line starting with prefix; return the rest."""
        while True:
            try:
                line = self.lines.get(timeout=timeout)
            except queue.Empty:
                self.fail("no %r from the client; saw %r; stderr:\n%s"
                          % (prefix, self.seen, self.dcc_stderr()))
            self.seen.append(line)
            if line.startswith(prefix):
                return line[len(prefix):]

    def state(self):
        self.send("state")
        fields = self.expect("state ").split(" ", 6)
        return dict(field.split("=", 1) for field in fields)

    def enroll_and_expect(self, command, result):
        self.send(command)
        self.assertEqual(int(self.expect("result ")), result)


@needs(DCC_CLIENT, "DCC_CLIENT")
class TestControlCenterClient(ClientTestCase):
    client_path = DCC_CLIENT

    def test_startup(self):
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        ready = self.start_dcc()
        self.assertIn("finger=1 face=0 iris=0 user=%s " % ME, ready)
        self.assertIn("thumbs=left-thumb ", ready)
        self.assertFalse(self.device_is_claimed())

    def test_enroll_rename_delete(self):
        self.start_dcc()

        # "Next" in the dialog: claim, then start; the dialog moves on to
        # the scanning page when it gets Enroll_AuthSuccess.
        self.send("enroll")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.assertTrue(self.device_is_claimed())

        self.emit("enroll-stage-passed")
        self.assertEqual(self.expect("pass "), "20")
        self.emit("enroll-retry-scan")
        self.assertEqual(self.expect("retry "),
                         "Cannot recognize|Lift your finger and place it on "
                         "the sensor again")
        self.emit("enroll-finger-not-centered")
        self.assertIn("Adjust the finger position", self.expect("retry "))
        for progress in ("40", "60", "80"):
            self.emit("enroll-stage-passed")
            self.assertEqual(self.expect("pass "), progress)

        self.device_mock.SetEnrolledFingers(ME, ["right-index-finger"])
        self.emit("enroll-completed", True)
        # The controller refreshes the list as soon as it hears about it.
        self.assertEqual(self.expect("thumbs "), "Fingerprint1")
        self.expect("completed")
        self.wait_released()
        state = self.state()
        self.assertEqual(int(state["stage"]), STAGE_SUCCESS)
        self.assertEqual(state["title"], "Fingerprint added")

        # A second one gets the next predefined name.
        self.send("enroll")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.device_mock.SetEnrolledFingers(
            ME, ["right-index-finger", "left-index-finger"])
        self.emit("enroll-completed", True)
        self.assertEqual(self.expect("thumbs "), "Fingerprint1|Fingerprint2")
        self.wait_released()

        self.send("rename Fingerprint1 Indicador")
        self.assertEqual(self.expect("thumbs "), "Indicador|Fingerprint2")

        # Delete: claim, delete, list, release.
        self.send("remove Indicador")
        self.assertEqual(self.expect("thumbs "), "Fingerprint2")
        self.wait_released()
        self.assertEqual(list(self.device.ListEnrolledFingers(ME)),
                         ["left-index-finger"])

    def test_cancel(self):
        self.start_dcc()
        self.send("enroll")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.emit("enroll-stage-passed")
        self.expect("pass ")
        # "Cancel" only stops the enrollment; the reader must be free again
        # without the client releasing its claim.
        self.send("stop")
        self.expect("disconnected")
        self.wait_released()
        self.assertEqual(int(self.state()["stage"]), STAGE_FAIL)
        # And a new attempt works.
        self.send("enroll")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.assertEqual(int(self.state()["stage"]), STAGE_PROCESSING)

    def test_failure(self):
        self.start_dcc()
        self.send("enroll")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.emit("enroll-failed", True)
        self.assertEqual(self.expect("failed "), "Scan failed|Scan suspended")
        self.wait_released()
        self.assertEqual(int(self.state()["stage"]), STAGE_FAIL)

    def test_duplicate(self):
        self.start_dcc()
        self.send("enroll")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        dbus.Interface(self.device, MOCK_IFACE).EmitSignal(
            DEVICE_IFACE, "EnrollStatus", "sb",
            ["enroll-duplicate", True])
        self.assertEqual(self.expect("failed "),
                         "The fingerprint already exists|Please scan other "
                         "fingers")
        self.wait_released()

    def test_authorization_denied(self):
        self.polkit_mock.SetAllowed(
            ["net.reactivated.fprint.device.verify"])
        self.start_dcc()
        self.send("enroll")
        self.assertEqual(int(self.expect("result ")), ENROLL_CLAIM_FAILED)
        self.assertFalse(self.device_is_claimed())

    def test_reader_disappears(self):
        self.start_dcc()
        self.send("enroll")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.emit("enroll-disconnected", True)
        self.expect("disconnected")
        self.wait_released()
        pump(timeout=0.2)

    def test_enroll_without_a_choice_uses_the_first_free_finger(self):
        # What the released Control Center does, whichever service it finds.
        self.device_mock.SetEnrolledFingers(ME, ["right-index-finger"])
        self.start_dcc()
        self.enroll_and_expect("enroll", ENROLL_AUTH_SUCCESS)
        self.complete_enroll()
        self.expect("completed")
        self.wait_released()
        self.assertEqual(self.stored_fingers(),
                         ["left-index-finger", "right-index-finger"])
        self.assertEqual(self.stored_names(),
                         {"left-index-finger": "Fingerprint1"})


@needs(DCC_CLIENT_NEW, "DCC_CLIENT_NEW")
class TestControlCenterClientNew(TestControlCenterClient):
    """The client that can choose: all of the above still holds."""
    client_path = DCC_CLIENT_NEW

    def free(self):
        self.send("free")
        choice, free = self.expect("fingers ").split(" ")
        return (int(choice.removeprefix("choice=")),
                [f for f in free.removeprefix("free=").split("|") if f])

    def test_choose_finger(self):
        self.device_mock.SetEnrolledFingers(ME, ["right-index-finger"])
        self.start_dcc()
        choice, free = self.free()
        self.assertEqual(choice, CHOICE_AVAILABLE)
        self.assertEqual(sorted(free), sorted(set(ALL_FINGERS)
                                              - {"right-index-finger"}))
        self.enroll_and_expect("enroll left-ring-finger", ENROLL_AUTH_SUCCESS)
        self.complete_enroll()
        self.assertEqual(self.expect("thumbs "),
                         "right-index-finger|Fingerprint1")
        self.wait_released()
        self.assertEqual(self.stored_fingers(),
                         ["left-ring-finger", "right-index-finger"])
        self.assertEqual(self.stored_names(),
                         {"left-ring-finger": "Fingerprint1"})
        self.assertNotIn("left-ring-finger", self.free()[1])

    def test_which_finger(self):
        self.device_mock.SetEnrolledFingers(ME, ["right-index-finger"])
        self.start_dcc()
        self.assertIn("where right-index-finger=right-index-finger",
                      self.seen)
        self.enroll_and_expect("enroll left-ring-finger", ENROLL_AUTH_SUCCESS)
        self.complete_enroll()
        self.assertEqual(self.expect("where "),
                         "Fingerprint1=left-ring-finger|"
                         "right-index-finger=right-index-finger")
        self.wait_released()
        self.send("rename Fingerprint1 Anular")
        self.assertEqual(self.expect("where "),
                         "Anular=left-ring-finger|"
                         "right-index-finger=right-index-finger")
        self.send("remove Anular")
        self.assertEqual(self.expect("where "),
                         "right-index-finger=right-index-finger")
        self.wait_released()

    def test_reader_full(self):
        self.start_dcc()
        self.enroll_and_expect("enroll left-thumb", ENROLL_AUTH_SUCCESS)
        self.emit("enroll-data-full", True)
        self.assertTrue(self.expect("failed ").startswith(
            "No room for another fingerprint|"))
        self.wait_released()

    def test_used_finger(self):
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        self.start_dcc()
        self.enroll_and_expect("enroll left-thumb", ENROLL_FAILED)
        # The client gives the reader back, and another finger works.
        self.wait_released()
        self.enroll_and_expect("enroll right-thumb", ENROLL_AUTH_SUCCESS)
        self.complete_enroll()
        self.wait_released()
        self.assertEqual(self.stored_fingers(), ["left-thumb", "right-thumb"])


@needs(OLD_BRIDGE, "OLD_BRIDGE")
class TestControlCenterClientNewOldBridge(TestControlCenterClientNew):
    """The new client with a service that cannot take the choice."""
    bridge_path = OLD_BRIDGE

    def test_choose_finger(self):
        self.start_dcc()
        self.assertEqual(self.free(), (CHOICE_UNAVAILABLE, []))

    def test_which_finger(self):
        self.device_mock.SetEnrolledFingers(ME, ["right-index-finger"])
        self.start_dcc()
        self.assertFalse([line for line in self.seen
                          if line.startswith("where ")])

    test_used_finger = None

    def test_reader_full(self):
        self.start_dcc()
        self.enroll_and_expect("enroll", ENROLL_AUTH_SUCCESS)
        self.emit("enroll-data-full", True)
        self.assertTrue(self.expect("failed ").startswith(
            "No room for another fingerprint|"))
        self.wait_released()


@needs(DCC_CLIENT_NEW, "DCC_CLIENT_NEW")
class TestTouchIdLimit(ClientTestCase):
    """Touch ID holds three fingerprints; other readers keep the default."""
    client_path = DCC_CLIENT_NEW
    device_name = TOUCH_ID_NAME

    def test_limit(self):
        self.start_dcc()
        self.assertIn("max 3", self.seen)


@needs(OLD_BRIDGE, "OLD_BRIDGE")
class TestTouchIdLimitOldBridge(TestTouchIdLimit):
    bridge_path = OLD_BRIDGE

    def test_limit(self):
        self.start_dcc()
        self.assertFalse([line for line in self.seen
                          if line.startswith("max ")])


class DialogTestCase(ClientTestCase):
    client_path = DCC_DIALOG

    def dialog(self, **expected):
        """Wait until the dialog looks as expected; return all about it."""
        deadline = time.monotonic() + 5
        while True:
            self.send("dialog")
            state = dict(field.split("=", 1) for field
                         in self.expect("dialog ").split(" "))
            if all(state[key] == value for key, value in expected.items()):
                return state
            self.assertLess(time.monotonic(), deadline,
                            "expected %r, got %r" % (expected, state))
            time.sleep(0.05)

    def do(self, command):
        self.send(command)
        self.expect("done " + command.split(" ")[0])


@needs(DCC_DIALOG, "DCC_DIALOG")
class TestDialog(DialogTestCase):
    """AddFingerDialog.qml itself, driven with mouse and keyboard events."""

    def open_and_choose(self, finger):
        self.start_dcc()
        self.send("show")
        self.expect("fingers")
        self.do("click " + finger)
        self.dialog(finger=finger, next="1")

    def test_enroll_the_chosen_finger(self):
        self.device_mock.SetEnrolledFingers(ME, ["right-index-finger",
                                                 "left-thumb"])
        self.start_dcc()
        self.send("show")
        self.expect("fingers")
        state = self.dialog(window="1", page="0", selector="1", next="0")
        # Nothing is preselected, and used fingers are not offered.
        self.assertEqual(state["finger"], "")
        self.assertEqual(state["shown"], "Select_a_finger")
        self.assertEqual(sorted(state["list"].split("|")),
                         sorted(set(ALL_FINGERS) - {"right-index-finger",
                                                    "left-thumb"}))
        # One that is enrolled says so and cannot be picked.
        self.do("hover left-thumb")
        self.dialog(shown="Left_thumb_(already_enrolled)")
        self.do("click left-thumb")
        self.dialog(finger="", next="0")
        self.do("click left-ring-finger")
        self.dialog(finger="left-ring-finger", shown="Left_ring_finger",
                    next="1")
        self.do("next")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.dialog(window="1", page="1")
        # Hiding and showing the dialog did not cancel the enrollment.
        pump(timeout=0.3)
        self.assertTrue(self.device_is_claimed())
        self.assertNotIn("disconnected", self.seen)
        self.complete_enroll()
        self.expect("completed")
        self.wait_released()
        self.assertEqual(self.stored_fingers(),
                         ["left-ring-finger", "left-thumb",
                          "right-index-finger"])
        self.assertEqual(self.stored_names(),
                         {"left-ring-finger": "Fingerprint1"})

    def test_click_every_finger(self):
        self.start_dcc()
        self.send("show")
        self.expect("fingers")
        for finger in ALL_FINGERS:
            self.do("click " + finger)
            self.dialog(finger=finger, next="1",
                        shown=finger.replace("-", "_").capitalize())

    def test_arrow_keys(self):
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        self.start_dcc()
        self.send("show")
        self.expect("fingers")
        # From left to right, skipping the one in use.
        self.do("choose right-thumb")
        self.dialog(finger="right-thumb", next="1")

    def test_leaving_the_scan_page_still_cancels(self):
        self.open_and_choose("left-thumb")
        self.do("next")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.dialog(window="1", active="1", page="1")
        self.do("leave")
        self.expect("disconnected")
        self.wait_released()

    def test_late_focus_change_does_not_cancel(self):
        # The focus change caused by hiding the dialog arrives when the scan
        # page is already shown (aurora-0005 of dde-control-center).
        self.open_and_choose("left-thumb")
        self.do("late")
        self.do("next")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        pump(timeout=0.5)
        self.dialog(window="1", active="1", page="1")
        self.assertNotIn("disconnected", self.seen)
        self.assertTrue(self.device_is_claimed())
        # And leaving is still noticed afterwards.
        self.do("leave")
        self.expect("disconnected")
        self.wait_released()

    def test_retry_keeps_the_choice(self):
        self.open_and_choose("left-thumb")
        self.do("next")
        self.expect("result ")
        self.dialog(page="1")
        self.emit("enroll-failed", True)
        self.wait_released()
        self.do("retry")
        self.dialog(page="0", finger="left-thumb", shown="Left_thumb",
                    next="1")
        self.do("next")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.complete_enroll()
        self.wait_released()
        self.assertEqual(self.stored_fingers(), ["left-thumb"])

    def test_finger_enrolled_meanwhile(self):
        self.open_and_choose("left-thumb")
        # For example with fprintd-enroll in a terminal.
        self.device_mock.SetEnrolledFingers(ME, ["left-thumb"])
        self.do("next")
        self.assertEqual(int(self.expect("result ")), ENROLL_FAILED)
        state = self.dialog(window="1", page="0", finger="", next="0")
        self.assertEqual(state["shown"], "Select_a_finger")
        self.assertNotIn("left-thumb", state["list"].split("|"))
        self.assertEqual(self.stored_fingers(), ["left-thumb"])


@needs(DCC_DIALOG, "DCC_DIALOG")
@needs(OLD_BRIDGE, "OLD_BRIDGE")
class TestDialogOldBridge(DialogTestCase):
    bridge_path = OLD_BRIDGE

    def test_enroll_without_selector(self):
        self.start_dcc()
        self.send("show")
        self.expect("fingers")
        self.dialog(window="1", selector="0", next="1")
        self.do("next")
        self.assertEqual(int(self.expect("result ")), ENROLL_AUTH_SUCCESS)
        self.dialog(page="1")
        self.complete_enroll()
        self.wait_released()
        self.assertEqual(self.stored_fingers(), ["right-index-finger"])


if __name__ == "__main__":
    unittest.main(verbosity=2, warnings="ignore")
