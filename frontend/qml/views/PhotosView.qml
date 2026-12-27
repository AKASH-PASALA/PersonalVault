import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs
import "../theme"
import "../components"

Item {
    id: root

    property bool favoritesOnly: false
    property string activeCategory: ""
    property bool lightboxOpen: false

    function applyFilter() {
        vault.loadPhotos(searchField.text, activeCategory, favoritesOnly)
    }

    Connections {
        target: vault
        function onPhotoPreviewChanged() {
            root.lightboxOpen = Boolean(vault.photoPreview && vault.photoPreview.id)
        }
    }

    FileDialog {
        id: photoUploadDialog
        title: "Select Photograph to Encrypt & Add"
        nameFilters: [
            "Images (*.jpg *.jpeg *.png *.webp *.gif *.bmp *.tiff *.tif)",
            "All files (*)"
        ]
        onAccepted: vault.uploadPhoto(selectedFile.toString(), root.activeCategory || "Photos", false)
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 28
        spacing: 18

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            LuxuryTextField {
                id: searchField
                Layout.fillWidth: true
                Layout.minimumWidth: 150
                Layout.maximumWidth: 300
                leadingIcon: "search"
                placeholderText: "Search photographs..."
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
                    text: "Family"
                    active: root.activeCategory === "Family"
                    onClicked: { root.activeCategory = root.activeCategory === "Family" ? "" : "Family"; root.applyFilter() }
                }
                CategoryChip {
                    text: "Travel"
                    active: root.activeCategory === "Travel"
                    onClicked: { root.activeCategory = root.activeCategory === "Travel" ? "" : "Travel"; root.applyFilter() }
                }
            }

            LuxuryButton {
                Layout.fillWidth: false
                variant: "primary"
                text: "Upload Photo"
                iconName: "upload"
                buttonHeight: 40
                horizontalPadding: 16
                onClicked: photoUploadDialog.open()
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            ColumnLayout {
                visible: vault.photos.length === 0
                anchors.centerIn: parent
                spacing: 10
                IconGlyph { Layout.alignment: Qt.AlignHCenter; name: "photo"; glyphSize: 38; color: Theme.champagne }
                Text {
                    text: "Your private gallery is empty."
                    font.family: Theme.fontDisplay
                    font.pixelSize: 19
                    font.weight: Font.DemiBold
                    color: Theme.graphite
                    Layout.alignment: Qt.AlignHCenter
                }
                Text {
                    text: "Uploaded photos are encrypted with AES-256-GCM and decrypted only in memory."
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.textSmall + 1
                    color: Theme.graphiteSubtle
                    Layout.alignment: Qt.AlignHCenter
                }
            }

            GridView {
                visible: vault.photos.length > 0
                anchors.fill: parent
                clip: true
                cellWidth: Math.max(230, Math.floor(width / Math.max(2, Math.floor(width / 250))))
                cellHeight: 248
                model: vault.photos

                delegate: Item {
                    width: GridView.view.cellWidth
                    height: GridView.view.cellHeight

                    // Pearl gallery matte frame
                    LuxuryCard {
                        anchors.fill: parent
                        anchors.margins: 9
                        padding: 10
                        radius: Theme.radiusLg
                        hoverLift: true
                        interactive: true
                        onClicked: vault.previewPhoto(
                            modelData.id,
                            modelData.filename,
                            modelData.file_type,
                            modelData.file_size,
                            modelData.category
                        )

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 8

                            Rectangle {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                radius: Theme.radiusSm
                                color: Theme.ivoryBg
                                clip: true

                                Image {
                                    anchors.fill: parent
                                    fillMode: Image.PreserveAspectCrop
                                    smooth: true
                                    cache: false
                                    source: modelData.image_url || ""
                                    opacity: status === Image.Ready ? 1.0 : 0.0
                                    Behavior on opacity { NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
                                }

                                LoadingRing {
                                    anchors.centerIn: parent
                                    visible: !modelData.image_url
                                    ringSize: 22
                                    strokeColor: Theme.champagneDark
                                    trackColor: Theme.champagneLight
                                }
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                Layout.leftMargin: 4
                                Layout.rightMargin: 2
                                spacing: 6

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Text {
                                        text: modelData.filename || ""
                                        font.family: Theme.fontFamily
                                        font.pixelSize: Theme.textSmall
                                        font.weight: Font.Medium
                                        color: Theme.graphite
                                        elide: Text.ElideMiddle
                                        Layout.fillWidth: true
                                    }
                                    Text {
                                        text: (modelData.size_label || "") + "  ·  " + (modelData.category || "Photos")
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 10
                                        color: Theme.graphiteSubtle
                                    }
                                }

                                Rectangle {
                                    width: 26; height: 26; radius: 13
                                    color: favPhotoMouse.containsMouse ? Theme.ivoryBg : "transparent"
                                    IconGlyph {
                                        anchors.centerIn: parent
                                        name: modelData.is_favorite ? "star-filled" : "star"
                                        glyphSize: 13
                                        color: modelData.is_favorite ? Theme.accentRed : Theme.champagneDark
                                    }
                                    MouseArea {
                                        id: favPhotoMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        preventStealing: true
                                        cursorShape: Qt.PointingHandCursor
                                        onPressed: function(mouse) { mouse.accepted = true }
                                        onClicked: function(mouse) {
                                            mouse.accepted = true
                                            vault.togglePhotoFavorite(modelData.id, !modelData.is_favorite)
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

    // ── Animated Lightbox Preview Modal ──────────────────────────────────────
    VaultModal {
        opened: root.lightboxOpen
        title: vault.photoPreview.filename || "Photograph"
        subtitle: (vault.photoPreview.size_label || "") + "  ·  " + (vault.photoPreview.category || "Photos") + "  ·  In-memory decrypted preview"
        modalWidth: 880
        modalHeight: 650
        onClosed: {
            root.lightboxOpen = false
            vault.clearPhotoPreview()
        }

        ColumnLayout {
            anchors.fill: parent
            spacing: 14

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: Theme.radiusMd
                color: Theme.ivoryBg
                border.width: 1
                border.color: Theme.borderSoft
                clip: true

                Image {
                    anchors.fill: parent
                    anchors.margins: 14
                    fillMode: Image.PreserveAspectFit
                    smooth: true
                    cache: false
                    source: vault.photoPreview.image_url || ""
                    scale: root.lightboxOpen ? 1.0 : 0.96
                    Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutQuint } }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                LuxuryButton {
                    variant: "danger"
                    text: "Delete Photo"
                    iconName: "trash"
                    onClicked: {
                        if (vault.photoPreview.id) {
                            vault.deletePhoto(vault.photoPreview.id)
                            root.lightboxOpen = false
                        }
                    }
                }
                Item { Layout.fillWidth: true }
                LuxuryButton {
                    variant: "primary"
                    text: "Close Preview"
                    onClicked: {
                        root.lightboxOpen = false
                        vault.clearPhotoPreview()
                    }
                }
            }
        }
    }
}
