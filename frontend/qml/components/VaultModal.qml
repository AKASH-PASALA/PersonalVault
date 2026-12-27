import QtQuick
import QtQuick.Layouts
import "../theme"

Item {
    id: root

    property bool opened: false
    property int modalWidth: 520
    property int modalHeight: 480
    property string title: ""
    property string subtitle: ""

    default property alias contentData: modalBody.data

    signal closed()

    anchors.fill: parent
    visible: opacity > 0.01
    opacity: opened ? 1.0 : 0.0
    z: 90

    Behavior on opacity {
        NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic }
    }

    // Warm frosted scrim
    Rectangle {
        anchors.fill: parent
        color: Theme.scrimColor
        MouseArea {
            anchors.fill: parent
            onClicked: root.closed()
        }
    }

    LuxuryCard {
        id: dialogCard
        width: Math.max(300, Math.min(root.modalWidth, root.width - 40))
        height: Math.max(260, Math.min(root.modalHeight, root.height - 40))
        anchors.centerIn: parent
        radius: Theme.radiusXl
        shadowBlur: 0.62
        shadowOffsetY: 16
        padding: 24
        clipContent: true
        scale: root.opened ? 1.0 : 0.95

        Behavior on scale {
            NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutQuint }
        }

        // Stop clicks from bubbling to scrim
        MouseArea {
            anchors.fill: parent
            z: -1
        }

        ColumnLayout {
            anchors.fill: parent
            spacing: 14

            RowLayout {
                Layout.fillWidth: true
                spacing: 12

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2

                    Text {
                        text: root.title
                        font.family: Theme.fontDisplay
                        font.pixelSize: 20
                        font.weight: Font.DemiBold
                        color: Theme.graphite
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }

                    Text {
                        id: subtitleText
                        visible: root.subtitle !== ""
                        text: root.subtitle
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textSmall
                        color: Theme.graphiteSubtle
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }

                Rectangle {
                    id: closeBtn
                    Layout.preferredWidth: 34
                    Layout.preferredHeight: 34
                    Layout.alignment: Qt.AlignTop
                    radius: 17
                    color: closeMouse.containsMouse ? Theme.ivoryBg : "transparent"
                    border.width: 1
                    border.color: closeMouse.containsMouse ? Theme.borderMetallic : "transparent"

                    IconGlyph {
                        anchors.centerIn: parent
                        name: "x"
                        glyphSize: 15
                        color: Theme.graphite
                    }

                    MouseArea {
                        id: closeMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.closed()
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 1
                color: Theme.borderSoft
            }

            Item {
                id: modalBody
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
            }
        }
    }
}
