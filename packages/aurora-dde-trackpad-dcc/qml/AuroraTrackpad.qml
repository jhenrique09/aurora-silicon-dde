// SPDX-License-Identifier: GPL-3.0-or-later
import org.deepin.dcc 1.0

// The Control Center loads this object before the backend exists and wants it
// named after the plugin. It has no parent on purpose: it never shows, and
// the items of AuroraTrackpadMain.qml go into the Touchpad page of the mouse
// plugin instead.
DccObject {
    name: "auroraTrackpad"
}
