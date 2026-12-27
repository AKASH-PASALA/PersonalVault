import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

Item {
    id: root

    signal navigateRequested(string sectionId)
    signal searchRequested()
    signal quickAction(string actionName)
    signal recentItemClicked(string itemType, int itemId)

    property string currentDateText: ""
    property string currentTimeText: ""

    function updateClock() {
        var now = new Date()
        currentDateText = now.toLocaleDateString(Qt.locale(), "dddd, MMMM d, yyyy")
        currentTimeText = now.toLocaleTimeString(Qt.locale(), "HH:mm:ss")
    }

    function categoryEntries() {
        var map = vault.stats.categories || {}
        var list = []
        var maxCount = 1
        for (var key in map) {
            var c = Number(map[key] || 0)
            if (c > maxCount) maxCount = c
            list.push({ name: key, count: c })
        }
        list.sort(function(a, b) { return b.count - a.count })
        for (var i = 0; i < list.length; i++) {
            list[i].ratio = list[i].count / maxCount
        }
        return list.slice(0, 6)
    }

    Timer {
        interval: 1000
        repeat: true
        running: root.visible
        triggeredOnStart: true
        onTriggered: root.updateClock()
    }

    onVisibleChanged: {
        if (visible) {
            entranceAnim.restart()
        }
    }

    ParallelAnimation {
        id: entranceAnim
        NumberAnimation { target: heroRow; property: "opacity"; from: 0; to: 1; duration: 420; easing.type: Easing.OutCubic }
        NumberAnimation { target: heroSlide; property: "y"; from: 16; to: 0; duration: 460; easing.type: Easing.OutQuint }
        SequentialAnimation {
            PauseAnimation { duration: 90 }
            ParallelAnimation {
                NumberAnimation { target: kpiGrid; property: "opacity"; from: 0; to: 1; duration: 460; easing.type: Easing.OutCubic }
                NumberAnimation { target: kpiSlide; property: "y"; from: 20; to: 0; duration: 500; easing.type: Easing.OutQuint }
            }
        }
        SequentialAnimation {
            PauseAnimation { duration: 170 }
            ParallelAnimation {
                NumberAnimation { target: lowerRow; property: "opacity"; from: 0; to: 1; duration: 480; easing.type: Easing.OutCubic }
                NumberAnimation { target: lowerSlide; property: "y"; from: 22; to: 0; duration: 520; easing.type: Easing.OutQuint }
            }
        }
    }

    Flickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: contentColumn.implicitHeight + 64
        clip: true

        ColumnLayout {
            id: contentColumn
            width: Math.min(parent.width - 64, 1260)
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 28
            spacing: 26

            // ── Greeting, Date/Time & Quick Actions ──────────────────────────
            GridLayout {
                id: heroRow
                Layout.fillWidth: true
                columns: contentColumn.width >= 960 ? 2 : 1
                columnSpacing: 20
                rowSpacing: 14
                transform: Translate { id: heroSlide; y: 0 }

                ColumnLayout {
                    spacing: 4
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0

                    Text {
                        text: root.currentDateText.toUpperCase()
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textCaption
                        font.weight: Font.DemiBold
                        font.letterSpacing: 1.4
                        color: Theme.accentRed
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }

                    Text {
                        text: vault.greeting() + "."
                        font.family: Theme.fontDisplay
                        font.pixelSize: Theme.textDisplay
                        font.weight: Font.DemiBold
                        color: Theme.graphite
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }

                    Text {
                        text: "Your local vault is unlocked and protected with AES-256-GCM."
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textBody + 1
                        color: Theme.graphiteMuted
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }

                // Precision digital clock capsule (explicit size so LuxuryCard never collapses)
                LuxuryCard {
                    id: clockCard
                    padding: 14
                    radius: Theme.radiusMd
                    shadowBlur: 0.30
                    shadowOffsetY: 5
                    Layout.fillWidth: false
                    Layout.preferredWidth: clockRow.implicitWidth + 28
                    Layout.minimumWidth: Math.min(clockRow.implicitWidth + 28, contentColumn.width)
                    Layout.preferredHeight: clockRow.implicitHeight + 28
                    Layout.alignment: contentColumn.width >= 960 ? Qt.AlignRight | Qt.AlignVCenter : Qt.AlignLeft

                    RowLayout {
                        id: clockRow
                        anchors.centerIn: parent
                        spacing: 12

                        ColumnLayout {
                            spacing: 0
                            Text {
                                text: root.currentTimeText
                                font.family: Theme.fontDisplay
                                font.pixelSize: 22
                                font.weight: Font.DemiBold
                                color: Theme.graphite
                            }
                            Text {
                                text: "LOCAL TIME"
                                font.family: Theme.fontFamily
                                font.pixelSize: 9
                                font.letterSpacing: 1.2
                                color: Theme.graphiteSubtle
                            }
                        }

                        Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 28; color: Theme.borderSoft }

                        LuxuryButton {
                            text: "New Note"
                            iconName: "plus"
                            variant: "primary"
                            buttonHeight: 38
                            horizontalPadding: 14
                            onClicked: root.quickAction("note")
                        }

                        LuxuryButton {
                            text: "Credential"
                            iconName: "key"
                            variant: "secondary"
                            buttonHeight: 38
                            horizontalPadding: 14
                            onClicked: root.quickAction("password")
                        }
                    }
                }
            }

            // ── Floating 3D-Depth KPI Cards Grid ─────────────────────────────
            GridLayout {
                id: kpiGrid
                Layout.fillWidth: true
                columns: width >= 980 ? 3 : 2
                columnSpacing: 18
                rowSpacing: 18
                transform: Translate { id: kpiSlide; y: 0 }

                StatCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 152
                    title: "Total Saved Items"
                    value: vault.stats.total_items || 0
                    subtitle: (vault.stats.storage_label || "0 B") + " encrypted on disk"
                    iconName: "shield"
                    highlight: true
                    onClicked: root.searchRequested()
                }

                StatCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 152
                    title: "Notes"
                    value: vault.stats.total_notes || 0
                    subtitle: "Encrypted personal entries"
                    iconName: "note"
                    onClicked: root.navigateRequested("notes")
                }

                StatCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 152
                    title: "Passwords"
                    value: vault.stats.total_passwords || 0
                    subtitle: "Protected site credentials"
                    iconName: "key"
                    onClicked: root.navigateRequested("passwords")
                }

                StatCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 152
                    title: "Important Links"
                    value: vault.stats.total_links || 0
                    subtitle: "Curated web bookmarks"
                    iconName: "link"
                    onClicked: root.navigateRequested("links")
                }

                StatCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 152
                    title: "Documents"
                    value: vault.stats.total_documents || 0
                    subtitle: "Encrypted PDF & files"
                    iconName: "doc"
                    onClicked: root.navigateRequested("documents")
                }

                StatCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 152
                    title: "Photos"
                    value: vault.stats.total_photos || 0
                    subtitle: "Private gallery images"
                    iconName: "photo"
                    onClicked: root.navigateRequested("photos")
                }
            }

            // ── Lower Editorial Row: Recent Activity & Category Balance ──────
            RowLayout {
                id: lowerRow
                Layout.fillWidth: true
                spacing: 18
                transform: Translate { id: lowerSlide; y: 0 }

                // Recently Accessed Items
                LuxuryCard {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 58
                    Layout.preferredHeight: 290
                    padding: 24

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 14

                        RowLayout {
                            Layout.fillWidth: true
                            ColumnLayout {
                                spacing: 2
                                Text {
                                    text: "Recently Accessed"
                                    font.family: Theme.fontDisplay
                                    font.pixelSize: 17
                                    font.weight: Font.DemiBold
                                    color: Theme.graphite
                                }
                                Text {
                                    text: "Cleared automatically when locked"
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.textCaption + 1
                                    color: Theme.graphiteSubtle
                                }
                            }
                            Item { Layout.fillWidth: true }
                            LuxuryButton {
                                text: "Search All"
                                iconName: "search"
                                variant: "ghost"
                                buttonHeight: 32
                                horizontalPadding: 12
                                onClicked: root.searchRequested()
                            }
                        }

                        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.borderSoft }

                        Item {
                            Layout.fillWidth: true
                            Layout.fillHeight: true

                            ColumnLayout {
                                visible: vault.recentItems.length === 0
                                anchors.centerIn: parent
                                spacing: 8

                                IconGlyph {
                                    Layout.alignment: Qt.AlignHCenter
                                    name: "shield"
                                    glyphSize: 28
                                    color: Theme.champagne
                                }
                                Text {
                                    text: "No items opened in this session yet."
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.textBody
                                    color: Theme.graphiteMuted
                                    Layout.alignment: Qt.AlignHCenter
                                }
                                Text {
                                    text: "Open a note, credential, document, or photo to see it here."
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.textSmall
                                    color: Theme.graphiteSubtle
                                    Layout.alignment: Qt.AlignHCenter
                                }
                            }

                            ListView {
                                visible: vault.recentItems.length > 0
                                anchors.fill: parent
                                model: vault.recentItems
                                spacing: 6
                                clip: true

                                delegate: Rectangle {
                                    width: ListView.view.width
                                    height: 46
                                    radius: Theme.radiusSm
                                    color: itemMouse.containsMouse ? Theme.ivoryBg : "transparent"

                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.leftMargin: 10
                                        anchors.rightMargin: 10
                                        spacing: 12

                                        Rectangle {
                                            width: 30; height: 30; radius: 9
                                            color: Theme.ivoryBg
                                            border.width: 1
                                            border.color: Theme.borderSoft
                                            IconGlyph {
                                                anchors.centerIn: parent
                                                glyphSize: 14
                                                color: Theme.graphite
                                                name: modelData.item_type === "password" ? "key"
                                                    : (modelData.item_type === "document" ? "doc"
                                                    : (modelData.item_type === "photo" ? "photo"
                                                    : (modelData.item_type === "link" ? "link" : "note")))
                                            }
                                        }

                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            spacing: 1
                                            Text {
                                                text: modelData.title || ""
                                                font.family: Theme.fontFamily
                                                font.pixelSize: Theme.textBody
                                                font.weight: Font.Medium
                                                color: Theme.graphite
                                                elide: Text.ElideRight
                                                Layout.fillWidth: true
                                            }
                                            Text {
                                                text: (modelData.subtitle || "") + (modelData.category ? "  ·  " + modelData.category : "")
                                                font.family: Theme.fontFamily
                                                font.pixelSize: Theme.textCaption + 1
                                                color: Theme.graphiteSubtle
                                                elide: Text.ElideRight
                                                Layout.fillWidth: true
                                            }
                                        }

                                        Text {
                                            text: modelData.accessed_at || ""
                                            font.family: Theme.fontFamily
                                            font.pixelSize: Theme.textCaption + 1
                                            color: Theme.graphiteSubtle
                                        }
                                    }

                                    MouseArea {
                                        id: itemMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: root.recentItemClicked(modelData.item_type, modelData.item_id)
                                    }
                                }
                            }
                        }
                    }
                }

                // Collection Balance / Categories Card
                LuxuryCard {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 42
                    Layout.preferredHeight: 290
                    padding: 24

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 14

                        RowLayout {
                            Layout.fillWidth: true
                            ColumnLayout {
                                spacing: 2
                                Text {
                                    text: "Vault Composition"
                                    font.family: Theme.fontDisplay
                                    font.pixelSize: 17
                                    font.weight: Font.DemiBold
                                    color: Theme.graphite
                                }
                                Text {
                                    text: (vault.stats.total_favorites || 0) + " items marked favorite"
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.textCaption + 1
                                    color: Theme.graphiteSubtle
                                }
                            }
                            Item { Layout.fillWidth: true }
                            IconGlyph {
                                name: "star-filled"
                                glyphSize: 15
                                color: Theme.accentRed
                            }
                        }

                        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.borderSoft }

                        Item {
                            id: compositionArea
                            Layout.fillWidth: true
                            Layout.fillHeight: true

                            readonly property var catList: root.categoryEntries()

                            Text {
                                visible: compositionArea.catList.length === 0
                                anchors.centerIn: parent
                                text: "Categories appear as you save items."
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.textSmall + 1
                                color: Theme.graphiteSubtle
                            }

                            ColumnLayout {
                                visible: compositionArea.catList.length > 0
                                width: parent.width
                                spacing: 12

                                Repeater {
                                    model: compositionArea.catList
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 5

                                        RowLayout {
                                            Layout.fillWidth: true
                                            Text {
                                                text: modelData.name
                                                font.family: Theme.fontFamily
                                                font.pixelSize: Theme.textSmall
                                                font.weight: Font.Medium
                                                color: Theme.graphite
                                                Layout.fillWidth: true
                                            }
                                            Text {
                                                text: modelData.count
                                                font.family: Theme.fontFamily
                                                font.pixelSize: Theme.textSmall
                                                font.weight: Font.DemiBold
                                                color: Theme.graphiteMuted
                                            }
                                        }

                                        Rectangle {
                                            Layout.fillWidth: true
                                            height: 6
                                            radius: 3
                                            color: Theme.ivoryBg

                                            Rectangle {
                                                height: parent.height
                                                radius: 3
                                                width: Math.max(8, parent.width * modelData.ratio)
                                                color: index === 0 ? Theme.accentRed : Theme.champagneDark
                                                Behavior on width { NumberAnimation { duration: 540; easing.type: Easing.OutQuint } }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
