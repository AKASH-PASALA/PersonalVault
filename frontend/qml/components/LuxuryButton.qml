import QtQuick
import QtQuick.Layouts
import "../theme"

Rectangle {
    id: root

    property string text: ""
    property string variant: "primary" // "primary" | "secondary" | "ghost" | "danger"
    property string iconName: ""
    property bool busy: false
    property bool enabledState: true
    property int horizontalPadding: 20
    property int buttonHeight: 40

    signal clicked()

    implicitHeight: buttonHeight
    implicitWidth: Math.max(
        iconName !== "" && text === "" ? buttonHeight : 96,
        contentRow.implicitWidth + horizontalPadding * 2
    )
    radius: Theme.radiusSm
    opacity: enabledState ? 1.0 : 0.52

    readonly property bool isHovered: mouseArea.containsMouse && enabledState
    readonly property bool isPressed: mouseArea.pressed && enabledState

    color: {
        if (variant === "primary") {
            return isPressed ? Theme.accentRedPress : (isHovered ? Theme.accentRedHover : Theme.accentRed)
        }
        if (variant === "danger") {
            return isPressed ? "#E8C9CA" : (isHovered ? "#F2DCDC" : Theme.accentRedSoft)
        }
        if (variant === "ghost") {
            return isPressed ? Theme.ivoryDeep : (isHovered ? "#EAE6DD" : "transparent")
        }
        return isPressed ? Theme.ivoryDeep : (isHovered ? "#F8F6F1" : Theme.pearlSurface)
    }

    border.width: variant === "secondary" ? 1 : (variant === "danger" ? 1 : 0)
    border.color: {
        if (variant === "secondary")
            return isHovered ? Theme.champagneDark : Theme.borderMetallic
        if (variant === "danger")
            return isHovered ? Theme.accentRed : "#E3C4C6"
        return "transparent"
    }

    scale: isPressed ? 0.985 : 1.0
    Behavior on scale { NumberAnimation { duration: 100; easing.type: Easing.OutCubic } }
    Behavior on color { ColorAnimation { duration: Theme.animFast } }
    Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

    RowLayout {
        id: contentRow
        anchors.centerIn: parent
        spacing: 8

        LoadingRing {
            visible: root.busy
            ringSize: 15
            strokeColor: root.variant === "primary" ? "#FFFFFF" : Theme.accentRed
            trackColor: root.variant === "primary" ? Qt.rgba(1, 1, 1, 0.3) : Theme.champagneLight
        }

        IconGlyph {
            visible: !root.busy && root.iconName !== ""
            name: root.iconName
            glyphSize: 15
            color: {
                if (root.variant === "primary") return "#FFFFFF"
                if (root.variant === "danger") return Theme.accentRed
                return Theme.graphite
            }
        }

        Text {
            visible: root.text !== ""
            text: root.text
            font.family: Theme.fontFamily
            font.pixelSize: Theme.textBody
            font.weight: root.variant === "primary" ? Font.DemiBold : Font.Medium
            font.letterSpacing: root.variant === "primary" ? 0.3 : 0.1
            color: {
                if (root.variant === "primary") return "#FFFFFF"
                if (root.variant === "danger") return Theme.accentRed
                return Theme.graphite
            }
        }
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: true
        enabled: root.enabledState && !root.busy
        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: root.clicked()
    }
}
