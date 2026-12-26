#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Just enough of org.deepin.dde.InputDevices1 on the session bus for the
mouse plugin of the Control Center to show its Touchpad page."""

import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib

from dbusmock.mockobject import DBusMockObject

NAME = 'org.deepin.dde.InputDevices1'
DEVICE = 'org.deepin.dde.InputDevice1.'

dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
name = dbus.service.BusName(NAME, bus, do_not_queue=True)

DBusMockObject(name, '/org/deepin/dde/InputDevices1', NAME,
               {'WheelSpeed': dbus.UInt32(1)})
mouse = DBusMockObject(name, '/org/deepin/dde/InputDevice1/Mouse', DEVICE + 'Mouse', {
    'Exist': True, 'LeftHanded': False, 'NaturalScroll': False, 'DoubleClick': dbus.Int32(400),
    'DisableTpad': False, 'AdaptiveAccelProfile': True, 'MotionAcceleration': 1.0})
mouse.AddProperties(DEVICE + 'TrackPoint', {'Exist': False, 'MotionAcceleration': 1.0})
DBusMockObject(name, '/org/deepin/dde/InputDevice1/TouchPad', DEVICE + 'TouchPad', {
    'Exist': True, 'TPadEnable': True, 'TapClick': True, 'NaturalScroll': True,
    'DisableIfTyping': True, 'MotionAcceleration': 1.0, 'PalmDetect': False,
    'PalmMinWidth': dbus.Int32(0), 'PalmMinZ': dbus.Int32(0)})

GLib.MainLoop().run()
