import QtQuick
import QtQuick.Effects
import "../theme"

Item {
    id: root

    property int radius: Theme.radiusLg
    property color surfaceColor: Theme.pearlSurface
    property color borderColor: Theme.borderSoft
    property bool glassEffect: false
    property bool hoverLift: false
    property bool interactive: false
    property bool selected: false
    property bool clipContent: false
    property real shadowBlur: 0.42
    property real shadowOffsetY: 8
    property real elevation: hovered ? 1.0 : 0.0
    property int padding: Theme.spaceLg

    property bool hovered: hoverHandler.hovered
    property bool pressed: false

    default property alias contentData: bodyContainer.data

    signal clicked()

    implicitWidth: bodyContainer.implicitWidth + padding * 2
    implicitHeight: bodyContainer.implicitHeight + padding * 2

    // Soft natural ambient shadow beneath floating card
    Rectangle {
        id: shadowSource
        anchors.fill: cardSurface
        radius: root.radius
        color: Theme.pearlSurface
        visible: false
    }

    MultiEffect {
        source: shadowSource
        anchors.fill: cardSurface
        shadowEnabled: true
        shadowColor: root.selected ? "#2EB3262D" : (root.hovered && root.hoverLift ? Theme.shadowStrong : Theme.shadowColor)
        shadowBlur: root.shadowBlur + (root.hoverLift ? root.elevation * 0.22 : 0)
        shadowVerticalOffset: root.shadowOffsetY + (root.hoverLift ? root.elevation * 4 : 0)
        shadowHorizontalOffset: 0
        autoPaddingEnabled: true
        Behavior on shadowVerticalOffset {
            NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic }
        }
        Behavior on shadowBlur {
            NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic }
        }
    }

    Rectangle {
        id: cardSurface
        anchors.fill: parent
        radius: root.radius
        color: root.glassEffect ? Theme.glassSurface : root.surfaceColor
        border.width: root.selected ? 1.4 : 1
        border.color: root.selected
                      ? Theme.accentRed
                      : (root.hovered && (root.hoverLift || root.interactive)
                         ? Theme.borderMetallic
                         : root.borderColor)

        transform: Translate {
            y: root.pressed ? 0 : (root.hoverLift && root.hovered ? -3 : 0)
            Behavior on y {
                NumberAnimation { duration: Theme.animFast; easing.type: Easing.OutCubic }
            }
        }

        Behavior on border.color {
            ColorAnimation { duration: Theme.animFast }
        }

        // Subtle glass specular top hairline sheen
        Rectangle {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.margins: 1
            height: Math.min(parent.height * 0.42, 46)
            radius: Math.max(2, root.radius - 1)
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, root.glassEffect ? 0.65 : 0.45) }
                GradientStop { position: 1.0; color: Qt.rgba(1, 1, 1, 0.0) }
            }
        }

        // Fine champagne metallic inner edge highlight
        Rectangle {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: root.radius
            anchors.rightMargin: root.radius
            height: 1
            color: Qt.rgba(1, 1, 1, 0.85)
        }

        Item {
            id: bodyContainer
            anchors.fill: parent
            anchors.margins: root.padding
            clip: root.clipContent
        }
    }

    HoverHandler {
        id: hoverHandler
        cursorShape: root.interactive ? Qt.PointingHandCursor : Qt.ArrowCursor
    }

    TapHandler {
        enabled: root.interactive
        onPressedChanged: root.pressed = pressed
        onTapped: root.clicked()
    }
}
