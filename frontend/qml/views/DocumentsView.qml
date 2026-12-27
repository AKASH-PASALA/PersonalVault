import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs
import "../theme"
import "../components"

Item {
    id: root

    property bool favoritesOnly: false
    property string activeCategory: ""
    property bool previewOpen: false
    property int pendingDownloadId: -1

    function applyFilter() {
        vault.loadDocuments(searchField.text, activeCategory, favoritesOnly)
    }

    function extBadge(filename) {
        if (!filename) return "FILE"
        var dot = filename.lastIndexOf(".")
        if (dot < 0) return "FILE"
        return filename.substring(dot + 1).toUpperCase().substring(0, 4)
    }

    Connections {
        target: vault
        function onDocumentPreviewChanged() {
            root.previewOpen = Boolean(vault.documentPreview && vault.documentPreview.id)
        }
    }

    FileDialog {
        id: uploadDialog
        title: "Select Document to Encrypt & Store"
        nameFilters: [
            "Supported documents (*.pdf *.txt *.md *.csv *.json *.rtf *.doc *.docx *.xls *.xlsx *.odt *.ods *.pptx)",
            "PDF files (*.pdf)",
            "All files (*)"
        ]
        onAccepted: vault.uploadDocument(selectedFile.toString(), root.activeCategory || "Documents", false)
    }

    FileDialog {
        id: saveDialog
        title: "Save Decrypted Document As"
        fileMode: FileDialog.SaveFile
        onAccepted: {
            if (root.pendingDownloadId > 0) {
                vault.saveDocumentToDisk(root.pendingDownloadId, selectedFile.toString())
                root.pendingDownloadId = -1
            }
        }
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
                placeholderText: "Search documents..."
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
                    text: "Finance"
                    active: root.activeCategory === "Finance"
                    onClicked: { root.activeCategory = root.activeCategory === "Finance" ? "" : "Finance"; root.applyFilter() }
                }
                CategoryChip {
                    text: "Personal"
                    active: root.activeCategory === "Personal"
                    onClicked: { root.activeCategory = root.activeCategory === "Personal" ? "" : "Personal"; root.applyFilter() }
                }
            }

            LuxuryButton {
                Layout.fillWidth: false
                variant: "primary"
                text: "Upload Document"
                iconName: "upload"
                buttonHeight: 40
                horizontalPadding: 16
                onClicked: uploadDialog.open()
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            ColumnLayout {
                visible: vault.documents.length === 0
                anchors.centerIn: parent
                spacing: 10
                IconGlyph { Layout.alignment: Qt.AlignHCenter; name: "doc"; glyphSize: 38; color: Theme.champagne }
                Text {
                    text: "No encrypted documents stored yet."
                    font.family: Theme.fontDisplay
                    font.pixelSize: 19
                    font.weight: Font.DemiBold
                    color: Theme.graphite
                    Layout.alignment: Qt.AlignHCenter
                }
                Text {
                    text: "Files are encrypted with AES-256-GCM before touching local storage."
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.textSmall + 1
                    color: Theme.graphiteSubtle
                    Layout.alignment: Qt.AlignHCenter
                }
            }

            ListView {
                visible: vault.documents.length > 0
                anchors.fill: parent
                clip: true
                spacing: 12
                model: vault.documents

                delegate: LuxuryCard {
                    width: ListView.view.width
                    height: 82
                    padding: 18
                    radius: Theme.radiusLg
                    hoverLift: true
                    shadowBlur: 0.25
                    shadowOffsetY: 4

                    RowLayout {
                        anchors.fill: parent
                        spacing: 16

                        // Crisp luxury file-type badge
                        Rectangle {
                            width: 48; height: 48; radius: 12
                            color: modelData.file_type === "application/pdf" ? Theme.accentRedSoft : Theme.ivoryBg
                            border.width: 1
                            border.color: modelData.file_type === "application/pdf" ? "#E5C1C3" : Theme.borderSoft
                            Text {
                                anchors.centerIn: parent
                                text: root.extBadge(modelData.filename)
                                font.family: Theme.fontFamily
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                font.letterSpacing: 0.8
                                color: modelData.file_type === "application/pdf" ? Theme.accentRed : Theme.graphite
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 3
                            Text {
                                text: modelData.filename || ""
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.textBody + 1
                                font.weight: Font.DemiBold
                                color: Theme.graphite
                                elide: Text.ElideMiddle
                                Layout.fillWidth: true
                            }
                            Text {
                                text: (modelData.size_label || "") + "  ·  " + (modelData.category || "Documents") + "  ·  Encrypted"
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.textSmall
                                color: Theme.graphiteSubtle
                            }
                        }

                        Rectangle {
                            width: 32; height: 32; radius: 16
                            color: favDocMouse.containsMouse ? Theme.ivoryBg : "transparent"
                            IconGlyph {
                                anchors.centerIn: parent
                                name: modelData.is_favorite ? "star-filled" : "star"
                                glyphSize: 14
                                color: modelData.is_favorite ? Theme.accentRed : Theme.champagneDark
                            }
                            MouseArea {
                                id: favDocMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: vault.toggleDocumentFavorite(modelData.id, !modelData.is_favorite)
                            }
                        }

                        LuxuryButton {
                            variant: "secondary"
                            text: "Preview"
                            iconName: "eye"
                            buttonHeight: 34
                            horizontalPadding: 14
                            onClicked: vault.previewDocument(
                                modelData.id,
                                modelData.filename,
                                modelData.file_type,
                                modelData.file_size,
                                modelData.category
                            )
                        }

                        LuxuryButton {
                            variant: "ghost"
                            iconName: "download"
                            buttonHeight: 34
                            horizontalPadding: 10
                            onClicked: {
                                root.pendingDownloadId = modelData.id
                                saveDialog.currentFile = "file:///" + modelData.filename
                                saveDialog.open()
                            }
                        }

                        LuxuryButton {
                            variant: "ghost"
                            iconName: "trash"
                            buttonHeight: 34
                            horizontalPadding: 10
                            onClicked: vault.deleteDocument(modelData.id)
                        }
                    }
                }
            }
        }
    }

    // ── Animated In-Memory Document Preview Modal ────────────────────────────
    VaultModal {
        opened: root.previewOpen
        title: vault.documentPreview.filename || "Document Preview"
        subtitle: (vault.documentPreview.size_label || "") + "  ·  Decrypted in memory only"
        modalWidth: 780
        modalHeight: 620
        onClosed: {
            root.previewOpen = false
            vault.clearDocumentPreview()
        }

        ColumnLayout {
            anchors.fill: parent
            spacing: 14

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: Theme.radiusMd
                color: Theme.recessedField
                border.width: 1
                border.color: Theme.borderSoft
                clip: true

                // PDF page 1 rendered in memory via QtPdf
                Flickable {
                    visible: vault.documentPreview.mode === "image"
                    anchors.fill: parent
                    anchors.margins: 12
                    contentWidth: width
                    contentHeight: pdfImg.paintedHeight
                    clip: true

                    Image {
                        id: pdfImg
                        width: parent.width
                        fillMode: Image.PreserveAspectFit
                        smooth: true
                        cache: false
                        source: vault.documentPreview.image_url || ""
                    }
                }

                // Inline text preview for TXT/MD/CSV/JSON
                Flickable {
                    visible: vault.documentPreview.mode === "text"
                    anchors.fill: parent
                    anchors.margins: 16
                    contentWidth: width
                    contentHeight: docText.implicitHeight
                    clip: true

                    Text {
                        id: docText
                        width: parent.width
                        wrapMode: Text.Wrap
                        font.family: "Consolas"
                        font.pixelSize: 12
                        color: Theme.graphite
                        text: vault.documentPreview.text || ""
                    }
                }

                // Metadata fallback for binary office formats
                ColumnLayout {
                    visible: vault.documentPreview.mode === "metadata"
                    anchors.centerIn: parent
                    spacing: 10
                    IconGlyph { Layout.alignment: Qt.AlignHCenter; name: "doc"; glyphSize: 44; color: Theme.champagneDark }
                    Text {
                        text: "Binary format ready for secure download."
                        font.family: Theme.fontDisplay
                        font.pixelSize: 17
                        font.weight: Font.DemiBold
                        color: Theme.graphite
                        Layout.alignment: Qt.AlignHCenter
                    }
                    Text {
                        text: vault.documentPreview.file_type || ""
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textSmall
                        color: Theme.graphiteSubtle
                        Layout.alignment: Qt.AlignHCenter
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                LuxuryButton {
                    variant: "secondary"
                    text: "Close"
                    onClicked: {
                        root.previewOpen = false
                        vault.clearDocumentPreview()
                    }
                }
                LuxuryButton {
                    variant: "primary"
                    text: "Save Decrypted Copy"
                    iconName: "download"
                    onClicked: {
                        if (vault.documentPreview.id) {
                            root.pendingDownloadId = vault.documentPreview.id
                            saveDialog.currentFile = "file:///" + (vault.documentPreview.filename || "document")
                            saveDialog.open()
                        }
                    }
                }
            }
        }
    }
}
