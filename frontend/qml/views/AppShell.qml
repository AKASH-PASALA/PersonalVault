import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

Item {
    id: root

    property string activeSection: "dashboard" // dashboard | notes | passwords | links | documents | photos
    property bool searchModalOpen: false

    readonly property var navItems: [
        { id: "dashboard", label: "Overview",   icon: "home",  subtitle: "Vault summary & recent activity" },
        { id: "notes",     label: "Notes",      icon: "note",  subtitle: "AES-256-GCM encrypted personal notes" },
        { id: "passwords", label: "Passwords",  icon: "key",   subtitle: "Encrypted credentials & generator" },
        { id: "links",     label: "Links",      icon: "link",  subtitle: "Curated bookmarks & references" },
        { id: "documents", label: "Documents",  icon: "doc",   subtitle: "Encrypted PDF & file storage" },
        { id: "photos",    label: "Photos",     icon: "photo", subtitle: "Private encrypted image gallery" }
    ]

    function navigateTo(sectionId) {
        if (activeSection === sectionId) return
        activeSection = sectionId
        pageContainer.opacity = 0
        pageSlide.y = 14
        pageTransition.restart()
    }

    function openSearch(initialQuery) {
        if (initialQuery !== undefined) {
            globalSearchInput.text = initialQuery
        }
        searchModalOpen = true
        if (globalSearchInput.text.trim() !== "") {
            vault.runGlobalSearch(globalSearchInput.text)
        }
        globalSearchInput.forceInputFocus()
    }

    function currentTitle() {
        for (var i = 0; i < navItems.length; i++) {
            if (navItems[i].id === activeSection) return navItems[i].label
        }
        return "Overview"
    }

    function currentSubtitle() {
        for (var i = 0; i < navItems.length; i++) {
            if (navItems[i].id === activeSection) return navItems[i].subtitle
        }
        return ""
    }

    ParallelAnimation {
        id: pageTransition
        NumberAnimation { target: pageContainer; property: "opacity"; to: 1.0; duration: 300; easing.type: Easing.OutCubic }
        NumberAnimation { target: pageSlide; property: "y"; to: 0; duration: 340; easing.type: Easing.OutQuint }
    }

    // Warm ivory workspace backdrop
    Rectangle {
        anchors.fill: parent
        color: Theme.ivoryBg
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        // ── Architectural Left Navigation Rail ───────────────────────────────
        Rectangle {
            Layout.fillHeight: true
            Layout.fillWidth: false
            Layout.preferredWidth: root.width < 1300 ? 224 : 244
            Layout.minimumWidth: 210
            Layout.maximumWidth: 250
            color: Theme.pearlSurface

            Rectangle {
                width: 1
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                anchors.right: parent.right
                color: Theme.borderSoft
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 22
                spacing: 24

                // Wordmark
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Layout.topMargin: 6

                    Rectangle {
                        width: 4
                        height: 24
                        radius: 2
                        color: Theme.accentRed
                    }

                    ColumnLayout {
                        spacing: 1
                        Text {
                            text: "PERSONALVAULT"
                            font.family: Theme.fontDisplay
                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                            font.letterSpacing: 2.6
                            color: Theme.graphite
                        }
                        Text {
                            text: "PRIVATE EDITION"
                            font.family: Theme.fontFamily
                            font.pixelSize: 9
                            font.letterSpacing: 1.6
                            color: Theme.graphiteSubtle
                        }
                    }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.borderSoft }

                // Navigation items
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    Repeater {
                        model: root.navItems
                        Rectangle {
                            id: navRow
                            readonly property bool isActive: root.activeSection === modelData.id
                            Layout.fillWidth: true
                            height: 44
                            radius: Theme.radiusSm
                            color: isActive
                                   ? Theme.ivoryBg
                                   : (navMouse.containsMouse ? "#F9F7F3" : "transparent")

                            Behavior on color { ColorAnimation { duration: Theme.animFast } }

                            // Signature red precision vertical indicator
                            Rectangle {
                                width: 3
                                height: navRow.isActive ? 20 : 0
                                radius: 1.5
                                color: Theme.accentRed
                                anchors.left: parent.left
                                anchors.leftMargin: 6
                                anchors.verticalCenter: parent.verticalCenter
                                Behavior on height { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutQuint } }
                            }

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 18
                                anchors.rightMargin: 12
                                spacing: 12

                                IconGlyph {
                                    name: modelData.icon
                                    glyphSize: 17
                                    color: navRow.isActive ? Theme.accentRed : Theme.graphiteMuted
                                }

                                Text {
                                    text: modelData.label
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.textBody + 1
                                    font.weight: navRow.isActive ? Font.DemiBold : Font.Medium
                                    color: navRow.isActive ? Theme.graphite : Theme.graphiteMuted
                                    Layout.fillWidth: true
                                }
                            }

                            MouseArea {
                                id: navMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.navigateTo(modelData.id)
                            }
                        }
                    }
                }

                Item { Layout.fillHeight: true }

                // Compact vault status card
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: statusCol.implicitHeight + 24
                    radius: Theme.radiusMd
                    color: Theme.ivoryBg
                    border.width: 1
                    border.color: Theme.borderSoft

                    ColumnLayout {
                        id: statusCol
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 6

                        RowLayout {
                            spacing: 7
                            Rectangle {
                                width: 7; height: 7; radius: 3.5
                                color: Theme.successText
                            }
                            Text {
                                text: "SESSION ACTIVE"
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.textCaption
                                font.weight: Font.DemiBold
                                font.letterSpacing: 1.0
                                color: Theme.graphiteMuted
                            }
                        }

                        Text {
                            text: (vault.stats.storage_label || "0 B") + " encrypted"
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textSmall
                            font.weight: Font.Medium
                            color: Theme.graphite
                        }

                        Text {
                            text: (vault.stats.total_favorites || 0) + " favorited items"
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textCaption + 1
                            color: Theme.graphiteSubtle
                        }
                    }
                }

                // Lock button
                LuxuryButton {
                    Layout.fillWidth: true
                    variant: "secondary"
                    text: "Lock Vault"
                    iconName: "lock"
                    buttonHeight: 40
                    onClicked: vault.lockVault()
                }
            }
        }

        // ── Main Content Stage ───────────────────────────────────────────────
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 0
            spacing: 0

            // Refined top header bar
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 74
                color: Theme.ivoryBg

                Rectangle {
                    height: 1
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    anchors.leftMargin: 32
                    anchors.rightMargin: 32
                    color: Theme.borderSoft
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 32
                    anchors.rightMargin: 32
                    spacing: 16

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        spacing: 2
                        Text {
                            text: root.currentTitle()
                            font.family: Theme.fontDisplay
                            font.pixelSize: 22
                            font.weight: Font.DemiBold
                            color: Theme.graphite
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                        }
                        Text {
                            text: root.currentSubtitle()
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textSmall
                            color: Theme.graphiteSubtle
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                        }
                    }

                    LoadingRing {
                        visible: vault.busy
                        ringSize: 20
                        strokeColor: Theme.accentRed
                        trackColor: Theme.champagne
                    }

                    // Global Search trigger pill
                    Rectangle {
                        Layout.fillWidth: false
                        Layout.preferredWidth: 250
                        Layout.minimumWidth: 160
                        Layout.maximumWidth: 270
                        height: 38
                        radius: 19
                        color: Theme.pearlSurface
                        border.width: 1
                        border.color: searchBarMouse.containsMouse ? Theme.champagneDark : Theme.borderSoft

                        Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 14
                            anchors.rightMargin: 14
                            spacing: 9

                            IconGlyph {
                                name: "search"
                                glyphSize: 15
                                color: Theme.graphiteSubtle
                            }

                            Text {
                                text: "Search vault..."
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.textSmall + 1
                                color: Theme.graphiteSubtle
                                Layout.fillWidth: true
                            }

                            Rectangle {
                                width: 32
                                height: 20
                                radius: 5
                                color: Theme.ivoryBg
                                border.width: 1
                                border.color: Theme.borderSoft
                                Text {
                                    anchors.centerIn: parent
                                    text: "⌘K"
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 9
                                    color: Theme.graphiteMuted
                                }
                            }
                        }

                        MouseArea {
                            id: searchBarMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.openSearch("")
                        }
                    }
                }
            }

            // Animated page stack
            Item {
                id: pageContainer
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumWidth: 0
                clip: true
                transform: Translate { id: pageSlide; y: 0 }

                DashboardView {
                    anchors.fill: parent
                    visible: root.activeSection === "dashboard"
                    onNavigateRequested: function(sectionId) { root.navigateTo(sectionId) }
                    onSearchRequested: root.openSearch("")
                    onQuickAction: function(actionName) {
                        if (actionName === "note") {
                            root.navigateTo("notes")
                            notesView.startNewNote()
                        } else if (actionName === "password") {
                            root.navigateTo("passwords")
                            passwordsView.openNewCredential()
                        } else if (actionName === "document") {
                            root.navigateTo("documents")
                        } else if (actionName === "photo") {
                            root.navigateTo("photos")
                        }
                    }
                    onRecentItemClicked: function(itemType, itemId) {
                        if (itemType === "note") {
                            root.navigateTo("notes")
                            vault.selectNote(itemId)
                        } else if (itemType === "password") {
                            root.navigateTo("passwords")
                            vault.selectPassword(itemId)
                        } else if (itemType === "link") {
                            root.navigateTo("links")
                        } else if (itemType === "document") {
                            root.navigateTo("documents")
                        } else if (itemType === "photo") {
                            root.navigateTo("photos")
                        }
                    }
                }

                NotesView {
                    id: notesView
                    anchors.fill: parent
                    visible: root.activeSection === "notes"
                }

                PasswordsView {
                    id: passwordsView
                    anchors.fill: parent
                    visible: root.activeSection === "passwords"
                }

                LinksView {
                    anchors.fill: parent
                    visible: root.activeSection === "links"
                }

                DocumentsView {
                    anchors.fill: parent
                    visible: root.activeSection === "documents"
                }

                PhotosView {
                    anchors.fill: parent
                    visible: root.activeSection === "photos"
                }
            }
        }
    }

    // ── Global Search Overlay Modal ──────────────────────────────────────────
    VaultModal {
        opened: root.searchModalOpen
        title: "Global Vault Search"
        subtitle: "Search notes, credentials metadata, links, documents, and photos"
        modalWidth: 640
        modalHeight: 540
        onClosed: root.searchModalOpen = false

        ColumnLayout {
            anchors.fill: parent
            spacing: 14

            RowLayout {
                Layout.fillWidth: true
                spacing: 10

                LuxuryTextField {
                    id: globalSearchInput
                    Layout.fillWidth: true
                    leadingIcon: "search"
                    placeholderText: "Type a keyword and press Enter..."
                    onAccepted: vault.runGlobalSearch(text)
                }

                LuxuryButton {
                    text: "Search"
                    variant: "primary"
                    buttonHeight: 44
                    onClicked: vault.runGlobalSearch(globalSearchInput.text)
                }
            }

            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentHeight: resultsCol.implicitHeight + 16
                clip: true

                ColumnLayout {
                    id: resultsCol
                    width: parent.width
                    spacing: 14

                    readonly property int totalCount:
                        (vault.searchResults.notes ? vault.searchResults.notes.length : 0) +
                        (vault.searchResults.passwords ? vault.searchResults.passwords.length : 0) +
                        (vault.searchResults.links ? vault.searchResults.links.length : 0) +
                        (vault.searchResults.documents ? vault.searchResults.documents.length : 0) +
                        (vault.searchResults.photos ? vault.searchResults.photos.length : 0)

                    Text {
                        visible: resultsCol.totalCount === 0
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: vault.searchResults.query
                              ? "No matching records found for \"" + vault.searchResults.query + "\"."
                              : "Enter a search query to locate encrypted records across your vault."
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textBody
                        color: Theme.graphiteSubtle
                        Layout.topMargin: 24
                    }

                    // Helper sections
                    Repeater {
                        model: [
                            { key: "notes",     label: "NOTES",     icon: "note",  section: "notes" },
                            { key: "passwords", label: "PASSWORDS", icon: "key",   section: "passwords" },
                            { key: "links",     label: "LINKS",     icon: "link",  section: "links" },
                            { key: "documents", label: "DOCUMENTS", icon: "doc",   section: "documents" },
                            { key: "photos",    label: "PHOTOS",    icon: "photo", section: "photos" }
                        ]

                        ColumnLayout {
                            id: groupCol
                            readonly property var sectionMeta: modelData
                            readonly property var items: vault.searchResults[modelData.key] || []
                            visible: items.length > 0
                            Layout.fillWidth: true
                            spacing: 6

                            Text {
                                text: modelData.label + " (" + groupCol.items.length + ")"
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.textCaption
                                font.weight: Font.DemiBold
                                font.letterSpacing: 1.2
                                color: Theme.accentRed
                            }

                            Repeater {
                                model: groupCol.items
                                Rectangle {
                                    Layout.fillWidth: true
                                    height: 46
                                    radius: Theme.radiusSm
                                    color: rowHover.containsMouse ? Theme.ivoryBg : Theme.recessedField
                                    border.width: 1
                                    border.color: Theme.borderSoft

                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.leftMargin: 12
                                        anchors.rightMargin: 12
                                        spacing: 10

                                        IconGlyph {
                                            name: groupCol.sectionMeta.icon
                                            glyphSize: 15
                                            color: Theme.graphiteMuted
                                        }

                                        Text {
                                            text: modelData.title || modelData.website_name || modelData.filename || ""
                                            font.family: Theme.fontFamily
                                            font.pixelSize: Theme.textBody
                                            font.weight: Font.Medium
                                            color: Theme.graphite
                                            elide: Text.ElideRight
                                            Layout.fillWidth: true
                                        }

                                        Text {
                                            text: modelData.category || ""
                                            font.family: Theme.fontFamily
                                            font.pixelSize: Theme.textCaption + 1
                                            color: Theme.graphiteSubtle
                                        }
                                    }

                                    MouseArea {
                                        id: rowHover
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: {
                                            root.searchModalOpen = false
                                            var sec = modelData.website_name !== undefined ? "passwords"
                                                    : (modelData.url !== undefined ? "links"
                                                    : (modelData.content !== undefined ? "notes"
                                                    : (modelData.file_type && modelData.file_type.indexOf("image/") === 0 ? "photos" : "documents")))
                                            root.navigateTo(sec)
                                            if (sec === "notes") vault.selectNote(modelData.id)
                                            if (sec === "passwords") vault.selectPassword(modelData.id)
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

    // Ctrl+K shortcut for global search
    Shortcut {
        sequence: "Ctrl+K"
        onActivated: root.openSearch("")
    }
}
