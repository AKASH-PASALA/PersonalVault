import QtQuick
import "../theme"

Item {
    id: root

    property string label: ""
    property string placeholderText: ""
    property alias text: input.text
    property bool passwordMode: false
    property bool showPassword: false
    property string leadingIcon: ""
    property bool readOnly: false
    property int fieldHeight: 44

    signal accepted()
    signal textEdited()

    implicitHeight: (label !== "" ? 22 : 0) + fieldHeight
    implicitWidth: 260

    function forceInputFocus() {
        input.forceActiveFocus()
    }

    Text {
        visible: root.label !== ""
        text: root.label.toUpperCase()
        font.family: Theme.fontFamily
        font.pixelSize: Theme.textCaption
        font.weight: Font.DemiBold
        font.letterSpacing: 1.1
        color: input.activeFocus ? Theme.accentRed : Theme.graphiteMuted
        anchors.top: parent.top
        anchors.left: parent.left
        Behavior on color { ColorAnimation { duration: Theme.animFast } }
    }

    Rectangle {
        id: fieldBox
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: root.fieldHeight
        radius: Theme.radiusSm
        color: input.activeFocus ? Theme.pearlSurface : Theme.recessedField
        border.width: input.activeFocus ? 1.4 : 1
        border.color: input.activeFocus
                      ? Theme.accentRed
                      : (hoverHandler.hovered ? Theme.champagneDark : Theme.borderSoft)

        Behavior on color { ColorAnimation { duration: Theme.animFast } }
        Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

        IconGlyph {
            id: leftGlyph
            visible: root.leadingIcon !== ""
            name: root.leadingIcon
            glyphSize: 16
            color: input.activeFocus ? Theme.accentRed : Theme.champagneDark
            anchors.left: parent.left
            anchors.leftMargin: 13
            anchors.verticalCenter: parent.verticalCenter
            Behavior on color { ColorAnimation { duration: Theme.animFast } }
        }

        TextInput {
            id: input
            anchors.left: leftGlyph.visible ? leftGlyph.right : parent.left
            anchors.leftMargin: leftGlyph.visible ? 10 : 14
            anchors.right: toggleBtn.visible ? toggleBtn.left : parent.right
            anchors.rightMargin: toggleBtn.visible ? 6 : 14
            anchors.verticalCenter: parent.verticalCenter
            font.family: Theme.fontFamily
            font.pixelSize: Theme.textBody + 1
            color: Theme.graphite
            selectionColor: Theme.accentRedSoft
            selectedTextColor: Theme.graphite
            clip: true
            readOnly: root.readOnly
            echoMode: (root.passwordMode && !root.showPassword) ? TextInput.Password : TextInput.Normal
            onAccepted: root.accepted()
            onTextEdited: root.textEdited()

            Text {
                visible: input.text === "" && !input.inputMethodComposing
                text: root.placeholderText
                font: input.font
                color: Theme.graphiteSubtle
                elide: Text.ElideRight
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
            }
        }

        Rectangle {
            id: toggleBtn
            visible: root.passwordMode
            width: 30
            height: 30
            radius: 8
            color: toggleMouse.containsMouse ? Theme.ivoryBg : "transparent"
            anchors.right: parent.right
            anchors.rightMargin: 7
            anchors.verticalCenter: parent.verticalCenter

            IconGlyph {
                anchors.centerIn: parent
                name: root.showPassword ? "eye-off" : "eye"
                glyphSize: 15
                color: toggleMouse.containsMouse ? Theme.graphite : Theme.champagneDark
            }

            MouseArea {
                id: toggleMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: root.showPassword = !root.showPassword
            }
        }

        HoverHandler {
            id: hoverHandler
        }
    }
}
