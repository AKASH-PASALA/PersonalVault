import QtQuick
import "../theme"

Rectangle {
    id: root

    property string text: ""
    property bool active: false

    signal clicked()

    implicitHeight: 30
    implicitWidth: chipLabel.implicitWidth + 26
    radius: 15
    color: active ? Theme.graphite : (mouseArea.containsMouse ? "#EAE6DD" : Theme.pearlSurface)
    border.width: 1
    border.color: active ? Theme.graphite : Theme.borderSoft

    Behavior on color { ColorAnimation { duration: Theme.animFast } }
    Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

    Text {
        id: chipLabel
        anchors.centerIn: parent
        text: root.text
        font.family: Theme.fontFamily
        font.pixelSize: Theme.textSmall
        font.weight: root.active ? Font.DemiBold : Font.Medium
        color: root.active ? "#FFFFFF" : Theme.graphiteMuted
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
