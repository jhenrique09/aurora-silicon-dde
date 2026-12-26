#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Helper for test_bridge.py, run under another uid: try to manage the
# fingerprints of the user given on the command line (expected to be
# refused), then our own.  Prints one JSON line and keeps the connection,
# and with it the claim, until stdin is closed.

import json
import pwd
import os
import sys

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

address, victim = sys.argv[1], sys.argv[2]
conn = Gio.DBusConnection.new_for_address_sync(
    address,
    Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT
    | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)


def call(method, signature, *args):
    try:
        reply = conn.call_sync(
            "org.deepin.dde.Authenticate1",
            "/org/deepin/dde/Authenticate1/Fingerprint",
            "org.deepin.dde.Authenticate1.Fingerprint", method,
            GLib.Variant(signature, args), None, Gio.DBusCallFlags.NONE,
            10000, None)
    except GLib.Error as err:
        return Gio.DBusError.get_remote_error(err) or err.message
    result = reply.unpack()
    return result[0] if result else "ok"


report = {
    "whoami": pwd.getpwuid(os.getuid()).pw_name,
    "list_root": call("ListFingers", "(s)", victim),
    "claim_root": call("Claim", "(sb)", victim, True),
    "delete_root": call("DeleteFinger", "(ss)", victim, "left-thumb"),
    "delete_all_root": call("DeleteAllFingers", "(s)", victim),
    "rename_root": call("RenameFinger", "(sss)", victim, "left-thumb", "x"),
    "free_root": call("ListFreeFingers", "(s)", victim),
    "enrolled_root": call("ListEnrolledFingers", "(s)", victim),
    "list_own": call("ListFingers", "(s)", ""),
    "free_own": call("ListFreeFingers", "(s)", ""),
    "claim_own": call("Claim", "(sb)", "", True),
    "enroll_own": call("Enroll", "(s)", "Mine"),
}
print(json.dumps(report), flush=True)
sys.stdin.read()
