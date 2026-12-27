import QtQuick
import QtQuick.Controls
import "../theme"

Item {
    id: root

    property string label: ""
    property string placeholderText: ""
    property alias text: editor.text
    property bool readOnly: false

    implicitHeight: 160
    implicitWidth: 320

    Text {
        visible: root.label !== ""
        text: root.label.toUpperCase()
        font.family: Theme.fontFamily
        font.pixelSize: Theme.textCaption
        font.weight: Font.DemiBold
        font.letterSpacing: 1.1
        color: editor.activeFocus ? Theme.accentRed : Theme.graphiteMuted
        anchors.top: parent.top
        anchors.left: parent.left
    }

    Rectangle {
        anchors.top: parent.top
        anchors.topMargin: root.label !== "" ? 22 : 0
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        radius: Theme.radiusSm
        color: editor.activeFocus ? Theme.pearlSurface : Theme.recessedField
        border.width: editor.activeFocus ? 1.4 : 1
        border.color: editor.activeFocus ? Theme.accentRed : Theme.borderSoft
        Behavior on color { ColorAnimation { duration: Theme.animFast } }
        Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

        ScrollView {
            id: contentScroll
            anchors.fill: parent
            anchors.margins: 10
            clip: true
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

            TextArea {
                id: editor
                width: contentScroll.availableWidth
                wrapMode: TextArea.Wrap
                font.family: Theme.fontFamily
                font.pixelSize: Theme.textBody + 1
                color: Theme.graphite
                selectionColor: Theme.accentRedSoft
                selectedTextColor: Theme.graphite
                readOnly: root.readOnly
                background: Item {}

                Text {
                    visible: editor.text === "" && !editor.inputMethodComposing && root.placeholderText !== ""
                    text: root.placeholderText
                    font: editor.font
                    color: Theme.graphiteSubtle
                    wrapMode: Text.WordWrap
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.leftMargin: editor.leftPadding
                    anchors.rightMargin: editor.rightPadding
                    anchors.topMargin: editor.topPadding
                }
            }
        }
    }
}
