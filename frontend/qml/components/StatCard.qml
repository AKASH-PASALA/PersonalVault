import QtQuick
import QtQuick.Layouts
import "../theme"

LuxuryCard {
    id: root

    property string title: ""
    property int value: 0
    property string valueText: ""
    property string subtitle: ""
    property string iconName: "shield"
    property bool highlight: false

    property real animatedValue: 0
    hoverLift: true
    interactive: true
    padding: 20
    radius: Theme.radiusLg

    onValueChanged: {
        countAnim.to = value
        countAnim.restart()
    }

    Component.onCompleted: {
        countAnim.to = value
        countAnim.start()
    }

    NumberAnimation {
        id: countAnim
        target: root
        property: "animatedValue"
        duration: 620
        easing.type: Easing.OutQuint
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 14

        RowLayout {
            Layout.fillWidth: true

            Rectangle {
                width: 38
                height: 38
                radius: 12
                color: root.highlight ? Theme.accentRedSoft : Theme.ivoryBg
                border.width: 1
                border.color: root.highlight ? "#E8C5C7" : Theme.borderSoft

                IconGlyph {
                    anchors.centerIn: parent
                    name: root.iconName
                    glyphSize: 17
                    color: root.highlight ? Theme.accentRed : Theme.graphite
                }
            }

            Item { Layout.fillWidth: true }

            // Subtle precision metallic dot
            Rectangle {
                width: 6
                height: 6
                radius: 3
                color: root.highlight ? Theme.accentRed : Theme.champagne
            }
        }

        ColumnLayout {
            spacing: 2

            Text {
                text: root.valueText !== "" ? root.valueText : Math.round(root.animatedValue).toString()
                font.family: Theme.fontDisplay
                font.pixelSize: 29
                font.weight: Font.DemiBold
                color: Theme.graphite
            }

            Text {
                text: root.title.toUpperCase()
                font.family: Theme.fontFamily
                font.pixelSize: Theme.textCaption
                font.weight: Font.DemiBold
                font.letterSpacing: 1.1
                color: Theme.graphiteMuted
            }

            Text {
                visible: root.subtitle !== ""
                text: root.subtitle
                font.family: Theme.fontFamily
                font.pixelSize: Theme.textSmall - 1
                color: Theme.graphiteSubtle
            }
        }
    }
}
