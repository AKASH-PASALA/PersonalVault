import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import "../theme"

Item {
    id: root

    property string message: ""
    property string level: "info" // "info" | "success" | "error"
    property bool showing: false

    width: Math.min(420, toastRow.implicitWidth + 36)
    height: 46
    visible: opacity > 0.01
    opacity: showing ? 1.0 : 0.0
    transform: Translate {
        y: root.showing ? 0 : 14
        Behavior on y { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic } }
    }

    Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic } }

    function show(msg, lvl) {
        message = msg
        level = lvl || "info"
        showing = true
        hideTimer.restart()
    }

    Timer {
        id: hideTimer
        interval: 3400
        onTriggered: root.showing = false
    }

    Rectangle {
        id: pillShadow
        anchors.fill: pill
        radius: 23
        color: Theme.pearlSurface
        visible: false
    }

    MultiEffect {
        source: pillShadow
        anchors.fill: pill
        shadowEnabled: true
        shadowColor: Theme.shadowStrong
        shadowBlur: 0.45
        shadowVerticalOffset: 6
        autoPaddingEnabled: true
    }

    Rectangle {
        id: pill
        anchors.fill: parent
        radius: 23
        color: root.level === "error"
               ? Theme.errorBg
               : (root.level === "success" ? Theme.successBg : Theme.pearlSurface)
        border.width: 1
        border.color: root.level === "error"
                      ? "#E0B9BC"
                      : (root.level === "success" ? "#C2DBC9" : Theme.borderMetallic)

        RowLayout {
            id: toastRow
            anchors.centerIn: parent
            spacing: 9

            Rectangle {
                width: 8
                height: 8
                radius: 4
                color: root.level === "error"
                       ? Theme.accentRed
                       : (root.level === "success" ? Theme.successText : Theme.champagneDark)
            }

            Text {
                text: root.message
                font.family: Theme.fontFamily
                font.pixelSize: Theme.textSmall + 1
                font.weight: Font.Medium
                color: root.level === "error"
                       ? Theme.errorText
                       : (root.level === "success" ? Theme.successText : Theme.graphite)
                elide: Text.ElideRight
                Layout.maximumWidth: 340
            }
        }
    }
}
