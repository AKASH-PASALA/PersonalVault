import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

Item {
    id: root

    property bool favoritesOnly: false
    property string activeCategory: ""
    property bool modalOpen: false
    property int editingId: 0
    property bool linkFavorite: false

    function applyFilter() {
        vault.loadLinks(searchField.text, activeCategory, favoritesOnly)
    }

    function openAddModal() {
        editingId = 0
        titleField.text = ""
        urlField.text = ""
        descField.text = ""
        catField.text = "General"
        linkFavorite = false
        modalOpen = true
        titleField.forceInputFocus()
    }

    function openEditModal(item) {
        editingId = item.id
        titleField.text = item.title || ""
        urlField.text = item.url || ""
        descField.text = item.description || ""
        catField.text = item.category || "General"
        linkFavorite = Boolean(item.is_favorite)
        modalOpen = true
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 28
        spacing: 18

        // Controls bar
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            LuxuryTextField {
                id: searchField
                Layout.fillWidth: true
                Layout.minimumWidth: 150
                Layout.maximumWidth: 300
                leadingIcon: "search"
                placeholderText: "Search saved links..."
                fieldHeight: 40
                onTextEdited: root.applyFilter()
                onAccepted: root.applyFilter()
            }

            Flow {
                Layout.fillWidth: true
                spacing: 6
                CategoryChip {
                    text: "All"
                    active: !root.favoritesOnly && root.activeCategory === ""
                    onClicked: { root.favoritesOnly = false; root.activeCategory = ""; root.applyFilter() }
                }
                CategoryChip {
                    text: "Favorites"
                    active: root.favoritesOnly
                    onClicked: { root.favoritesOnly = !root.favoritesOnly; root.applyFilter() }
                }
                CategoryChip {
                    text: "Reference"
                    active: root.activeCategory === "Reference"
                    onClicked: { root.activeCategory = root.activeCategory === "Reference" ? "" : "Reference"; root.applyFilter() }
                }
                CategoryChip {
                    text: "Finance"
                    active: root.activeCategory === "Finance"
                    onClicked: { root.activeCategory = root.activeCategory === "Finance" ? "" : "Finance"; root.applyFilter() }
                }
            }

            LuxuryButton {
                Layout.fillWidth: false
                variant: "primary"
                text: "Save Link"
                iconName: "plus"
                buttonHeight: 40
                horizontalPadding: 16
                onClicked: root.openAddModal()
            }
        }

        // Empty state / card grid
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            ColumnLayout {
                visible: vault.links.length === 0
                anchors.centerIn: parent
                spacing: 10
                IconGlyph { Layout.alignment: Qt.AlignHCenter; name: "link"; glyphSize: 38; color: Theme.champagne }
                Text {
                    text: "No saved links yet."
                    font.family: Theme.fontDisplay
                    font.pixelSize: 19
                    font.weight: Font.DemiBold
                    color: Theme.graphite
                    Layout.alignment: Qt.AlignHCenter
                }
                Text {
                    text: "Keep important portals, documentation, and references neatly organized."
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.textSmall + 1
                    color: Theme.graphiteSubtle
                    Layout.alignment: Qt.AlignHCenter
                }
            }

            GridView {
                visible: vault.links.length > 0
                anchors.fill: parent
                clip: true
                cellWidth: Math.max(300, Math.floor(width / Math.max(1, Math.floor(width / 320))))
                cellHeight: 168
                model: vault.links

                delegate: Item {
                    width: GridView.view.cellWidth
                    height: GridView.view.cellHeight

                    LuxuryCard {
                        anchors.fill: parent
                        anchors.margins: 8
                        padding: 20
                        radius: Theme.radiusLg
                        hoverLift: true

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 8

                            RowLayout {
                                Layout.fillWidth: true
                                Rectangle {
                                    width: 32; height: 32; radius: 10
                                    color: Theme.ivoryBg
                                    border.width: 1
                                    border.color: Theme.borderSoft
                                    IconGlyph { anchors.centerIn: parent; name: "link"; glyphSize: 15; color: Theme.accentRed }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Text {
                                        text: modelData.title || ""
                                        font.family: Theme.fontFamily
                                        font.pixelSize: Theme.textBody + 1
                                        font.weight: Font.DemiBold
                                        color: Theme.graphite
                                        elide: Text.ElideRight
                                        Layout.fillWidth: true
                                    }
                                    Text {
                                        text: (modelData.category || "General").toUpperCase()
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 9
                                        font.weight: Font.DemiBold
                                        font.letterSpacing: 1.0
                                        color: Theme.graphiteSubtle
                                    }
                                }
                                Rectangle {
                                    width: 28; height: 28; radius: 14
                                    color: favMouse.containsMouse ? Theme.ivoryBg : "transparent"
                                    IconGlyph {
                                        anchors.centerIn: parent
                                        name: modelData.is_favorite ? "star-filled" : "star"
                                        glyphSize: 14
                                        color: modelData.is_favorite ? Theme.accentRed : Theme.champagneDark
                                    }
                                    MouseArea {
                                        id: favMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: vault.toggleLinkFavorite(modelData.id, !modelData.is_favorite)
                                    }
                                }
                            }

                            Text {
                                text: modelData.url || ""
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.textSmall
                                color: Theme.graphiteMuted
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }

                            Text {
                                text: modelData.description || "No description provided."
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.textSmall - 1
                                color: Theme.graphiteSubtle
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }

                            Item { Layout.fillHeight: true }

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 6
                                LuxuryButton {
                                    variant: "secondary"
                                    text: "Open"
                                    iconName: "external"
                                    buttonHeight: 30
                                    horizontalPadding: 12
                                    onClicked: Qt.openUrlExternally(modelData.url)
                                }
                                LuxuryButton {
                                    variant: "ghost"
                                    iconName: "copy"
                                    buttonHeight: 30
                                    horizontalPadding: 8
                                    onClicked: vault.copyToClipboard(modelData.url)
                                }
                                Item { Layout.fillWidth: true }
                                LuxuryButton {
                                    variant: "ghost"
                                    iconName: "edit"
                                    buttonHeight: 30
                                    horizontalPadding: 8
                                    onClicked: root.openEditModal(modelData)
                                }
                                LuxuryButton {
                                    variant: "ghost"
                                    iconName: "trash"
                                    buttonHeight: 30
                                    horizontalPadding: 8
                                    onClicked: vault.deleteLink(modelData.id)
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    VaultModal {
        opened: root.modalOpen
        title: root.editingId > 0 ? "Edit Link" : "Save Website Link"
        subtitle: "Only http:// and https:// URLs are permitted"
        modalWidth: 480
        modalHeight: 420
        onClosed: root.modalOpen = false

        ColumnLayout {
            anchors.fill: parent
            spacing: 14

            LuxuryTextField { id: titleField; Layout.fillWidth: true; label: "Title"; placeholderText: "e.g., Tax Portal" }
            LuxuryTextField { id: urlField; Layout.fillWidth: true; label: "URL"; placeholderText: "https://example.com"; leadingIcon: "link" }
            LuxuryTextField { id: catField; Layout.fillWidth: true; label: "Category"; placeholderText: "General" }
            LuxuryTextArea { id: descField; Layout.fillWidth: true; Layout.fillHeight: true; label: "Description"; placeholderText: "Optional context note..." }

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                LuxuryButton {
                    variant: root.linkFavorite ? "danger" : "secondary"
                    iconName: root.linkFavorite ? "star-filled" : "star"
                    text: root.linkFavorite ? "Favorited" : "Favorite"
                    onClicked: root.linkFavorite = !root.linkFavorite
                }
                Item { Layout.fillWidth: true }
                LuxuryButton { variant: "secondary"; text: "Cancel"; onClicked: root.modalOpen = false }
                LuxuryButton {
                    variant: "primary"
                    text: "Save Link"
                    iconName: "check"
                    busy: vault.busy
                    onClicked: {
                        vault.saveLink(root.editingId, titleField.text, urlField.text, descField.text, catField.text, root.linkFavorite)
                        root.modalOpen = false
                    }
                }
            }
        }
    }
}
