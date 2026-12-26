// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import org.deepin.dtk 1.0 as D
import org.deepin.dcc 1.0

// Click settings of the built-in Force Touch trackpad, added to the Touchpad
// page ("MouseAndTouchpad/Touchpad") between its basic settings (weight 40)
// and its gestures (weight 50).
//
// dccData is the TrackpadClick backend. Everything here is hidden until the
// helper has reported a click level, so nothing shows on machines whose
// trackpad firmware plays the click itself.
DccObject {
    id: root

    readonly property var levels: ["light", "medium", "firm"]
    readonly property var keys: ["none", "info", "f13"]
    property bool onPage: false

    function touchpadPage(objects) {
        for (var i = 0; i < objects.length; i++) {
            if (objects[i].name === "MouseAndTouchpad" || objects[i].name === "Touchpad") {
                return true
            }
        }
        return false
    }

    function update(objects) {
        var found = touchpadPage(objects)
        if (found && !root.onPage) {
            // A message about an earlier change is stale by now.
            dccData.clearError()
        }
        if (found) {
            dccData.refresh()
        }
        root.onPage = found
    }

    Component.onCompleted: {
        root.onPage = touchpadPage(DccApp.currentObjects)
        dccData.refresh()
    }

    Connections {
        target: DccApp
        function onCurrentObjectsChanged(objects) {
            root.update(objects)
        }
    }

    // The settings are machine-wide: another program may have changed them.
    Connections {
        target: Qt.application
        function onStateChanged() {
            if (Qt.application.state === Qt.ApplicationActive && root.onPage) {
                dccData.refresh()
            }
        }
    }

    DccObject {
        accessibleId: "AuroraTrackpadClick"
        name: "AuroraTrackpadClick"
        parentName: "MouseAndTouchpad/Touchpad"
        displayName: qsTr("Click")
        weight: 42
        visible: dccData.available
        pageType: DccObject.Item

        page: ColumnLayout {
            Label {
                Layout.leftMargin: 10
                font.pixelSize: D.DTK.fontManager.t5.pixelSize
                font.weight: 500
                color: D.DTK.themeType === D.ApplicationHelper.LightType ?
                    Qt.rgba(0, 0, 0, 1) : Qt.rgba(1, 1, 1, 1)
                text: dccObj.displayName
            }
        }

        onParentItemChanged: item => {
            if (item) {
                item.topPadding = 8
                item.bottomPadding = 4
            }
        }
    }

    DccObject {
        accessibleId: "AuroraTrackpadClickGroup"
        name: "AuroraTrackpadClickGroup"
        parentName: "MouseAndTouchpad/Touchpad"
        weight: 44
        visible: dccData.available
        pageType: DccObject.Item

        DccObject {
            accessibleId: "AuroraTrackpadClickLevel"
            name: "ClickLevel"
            parentName: "MouseAndTouchpad/Touchpad/AuroraTrackpadClickGroup"
            displayName: qsTr("Click Level")
            description: qsTr("How firmly to press for a click. Applies immediately, for all users.")
            weight: 10
            enabled: !dccData.busy
            pageType: DccObject.Editor

            page: D.ComboBox {
                Accessible.id: "AuroraTrackpad_ClickLevel"
                flat: true
                model: [qsTr("Light"), qsTr("Medium"), qsTr("Firm")]
                currentIndex: root.levels.indexOf(dccData.level)
                onActivated: index => {
                    if (root.levels[index] !== dccData.level) {
                        dccData.setLevel(root.levels[index])
                    }
                    // Show what the helper reports, not what was picked.
                    currentIndex = Qt.binding(() => root.levels.indexOf(dccData.level))
                }
            }
        }

        DccObject {
            accessibleId: "AuroraTrackpadForceClick"
            name: "ForceClick"
            parentName: "MouseAndTouchpad/Touchpad/AuroraTrackpadClickGroup"
            displayName: qsTr("Force Click")
            description: dccData.forceLive !== dccData.forceSaved
                ? qsTr("The new key is used after a restart.")
                : dccData.forceSaved === "none"
                    ? qsTr("A deep press can send a key. Pick one, then assign it in Keyboard shortcuts.")
                    : qsTr("A deep press sends this key. Assign it to an action in Keyboard shortcuts.")
            weight: 20
            visible: dccData.forceAvailable
            enabled: !dccData.busy
            pageType: DccObject.Editor

            page: D.ComboBox {
                Accessible.id: "AuroraTrackpad_ForceClick"
                flat: true
                model: [qsTr("Disabled"), qsTr("Info key"), qsTr("F13 key")]
                currentIndex: root.keys.indexOf(dccData.forceSaved)
                onActivated: index => {
                    if (root.keys[index] !== dccData.forceSaved) {
                        dccData.setForceKey(root.keys[index])
                    }
                    currentIndex = Qt.binding(() => root.keys.indexOf(dccData.forceSaved))
                }
            }
        }

        DccObject {
            accessibleId: "AuroraTrackpadClickError"
            name: "ClickError"
            parentName: "MouseAndTouchpad/Touchpad/AuroraTrackpadClickGroup"
            weight: 30
            visible: dccData.error !== ""
            canSearch: false
            pageType: DccObject.Item

            page: Label {
                Accessible.id: "AuroraTrackpad_ClickError"
                leftPadding: 14
                rightPadding: 14
                topPadding: 8
                bottomPadding: 8
                wrapMode: Text.Wrap
                font: D.DTK.fontManager.t8
                text: dccData.error === "permission"
                    ? qsTr("Permission denied. The click settings were not changed.")
                    : qsTr("Could not save the click setting. The current value is shown.")
            }
        }

        page: DccGroupView {
        }

        onParentItemChanged: item => {
            if (item) {
                item.topPadding = 3
                item.bottomPadding = 8
            }
        }
    }
}
