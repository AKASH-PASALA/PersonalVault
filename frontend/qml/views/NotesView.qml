import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"

Item {
    id: root

    property int editingId: -1
    property bool favoritesOnly: false
    property string activeCategory: ""
    property bool noteFavorite: false

    function startNewNote() {
        editingId = 0
        titleField.text = ""
        categoryField.text = "General"
        contentArea.text = ""
        noteFavorite = false
        titleField.forceInputFocus()
    }

    function closeEditor() {
        editingId = -1
        titleField.text = ""
        categoryField.text = "General"
        contentArea.text = ""
        noteFavorite = false
        vault.clearSelectedNote()
    }

    function applyFilter() {
        vault.loadNotes(searchField.text, activeCategory, favoritesOnly)
    }

    function loadIntoEditor(note) {
        if (!note || !note.id) return
        editingId = note.id
        titleField.text = note.title || ""
        categoryField.text = note.category || "General"
        contentArea.text = note.content || ""
        noteFavorite = Boolean(note.is_favorite)
    }

    Connections {
        target: vault
        function onSelectedNoteChanged() {
            if (vault.selectedNote && vault.selectedNote.id) {
                root.loadIntoEditor(vault.selectedNote)
            }
        }
        function onNoteSaved() {
            root.closeEditor()
            searchField.text = ""
            root.activeCategory = ""
            root.favoritesOnly = false
        }
        function onNoteCategoriesChanged() {
            if (root.activeCategory !== "" && vault.noteCategories.indexOf(root.activeCategory) === -1) {
                root.activeCategory = ""
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: root.width < 1100 ? 20 : 28
        spacing: root.width < 1100 ? 16 : 22

        // ── Left Note List Column (Fixed responsive width, never starves editor) ──
        ColumnLayout {
            Layout.fillHeight: true
            Layout.fillWidth: false
            Layout.preferredWidth: root.width < 1100 ? 290 : (root.width < 1400 ? 320 : 360)
            Layout.minimumWidth: 260
            Layout.maximumWidth: 390
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                LuxuryTextField {
                    id: searchField
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    leadingIcon: "search"
                    placeholderText: "Search notes..."
                    fieldHeight: 40
                    onTextEdited: root.applyFilter()
                    onAccepted: root.applyFilter()
                }

                LuxuryButton {
                    Layout.fillWidth: false
                    Layout.preferredWidth: 40
                    Layout.minimumWidth: 40
                    variant: "primary"
                    iconName: "plus"
                    horizontalPadding: 0
                    buttonHeight: 40
                    onClicked: root.startNewNote()
                }
            }

            // Wraps gracefully if horizontal space gets tight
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
                Repeater {
                    model: vault.noteCategories
                    CategoryChip {
                        text: modelData
                        active: root.activeCategory === modelData
                        onClicked: {
                            root.activeCategory = root.activeCategory === modelData ? "" : modelData
                            root.applyFilter()
                        }
                    }
                }
            }

            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true

                ColumnLayout {
                    visible: vault.notes.length === 0
                    anchors.centerIn: parent
                    width: Math.max(0, parent.width - 24)
                    spacing: 8

                    IconGlyph {
                        Layout.alignment: Qt.AlignHCenter
                        name: "note"
                        glyphSize: 28
                        color: Theme.champagne
                    }
                    Text {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: "No encrypted notes yet."
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textBody
                        color: Theme.graphiteMuted
                    }
                }

                ListView {
                    visible: vault.notes.length > 0
                    anchors.fill: parent
                    model: vault.notes
                    spacing: 10
                    clip: true

                    delegate: LuxuryCard {
                        width: ListView.view.width
                        height: 86
                        padding: 15
                        radius: Theme.radiusMd
                        interactive: true
                        hoverLift: true
                        clipContent: true
                        selected: root.editingId === modelData.id
                        shadowBlur: 0.25
                        shadowOffsetY: 4
                        onClicked: {
                            root.loadIntoEditor(modelData)
                            vault.selectNote(modelData.id)
                        }

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 4

                            RowLayout {
                                Layout.fillWidth: true
                                Text {
                                    text: modelData.title || "Untitled"
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.textBody + 1
                                    font.weight: Font.DemiBold
                                    color: Theme.graphite
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                    Layout.minimumWidth: 0
                                }
                                IconGlyph {
                                    visible: Boolean(modelData.is_favorite)
                                    name: "star-filled"
                                    glyphSize: 13
                                    color: Theme.accentRed
                                }
                            }

                            Text {
                                text: (modelData.content || "").replace(/\n/g, " ")
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.textSmall
                                color: Theme.graphiteMuted
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                                Layout.minimumWidth: 0
                            }

                            Text {
                                text: (modelData.category || "General").toUpperCase()
                                font.family: Theme.fontFamily
                                font.pixelSize: 9
                                font.weight: Font.DemiBold
                                font.letterSpacing: 1.0
                                color: Theme.graphiteSubtle
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                        }
                    }
                }
            }
        }

        // ── Right Floating Editorial Note Editor ─────────────────────────────
        LuxuryCard {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 320
            padding: root.width < 1100 ? 22 : 28
            radius: Theme.radiusXl
            clipContent: true

            // Empty placeholder state (properly bounded & centered)
            Item {
                visible: root.editingId < 0
                anchors.fill: parent

                ColumnLayout {
                    anchors.centerIn: parent
                    width: Math.min(parent.width, 460)
                    spacing: 14

                    IconGlyph {
                        Layout.alignment: Qt.AlignHCenter
                        name: "note"
                        glyphSize: 40
                        color: Theme.champagne
                    }
                    Text {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: "Select a note or create a new entry."
                        font.family: Theme.fontDisplay
                        font.pixelSize: 20
                        font.weight: Font.DemiBold
                        color: Theme.graphite
                    }
                    Text {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: "Note content is encrypted individually with AES-256-GCM before storage."
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textSmall + 1
                        color: Theme.graphiteSubtle
                    }
                    LuxuryButton {
                        Layout.alignment: Qt.AlignHCenter
                        Layout.topMargin: 4
                        text: "Create First Note"
                        iconName: "plus"
                        variant: "primary"
                        onClicked: root.startNewNote()
                    }
                }
            }

            // Active editor
            ColumnLayout {
                visible: root.editingId >= 0
                anchors.fill: parent
                spacing: 16

                // Action bar pinned cleanly at top
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10

                    Text {
                        text: root.editingId > 0 ? "EDIT NOTE" : "NEW ENCRYPTED NOTE"
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textCaption
                        font.weight: Font.DemiBold
                        font.letterSpacing: 1.4
                        color: Theme.accentRed
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                    }

                    LuxuryButton {
                        Layout.fillWidth: false
                        variant: root.noteFavorite ? "danger" : "secondary"
                        iconName: root.noteFavorite ? "star-filled" : "star"
                        buttonHeight: 36
                        horizontalPadding: 12
                        onClicked: root.noteFavorite = !root.noteFavorite
                    }

                    LuxuryButton {
                        Layout.fillWidth: false
                        visible: root.editingId > 0
                        variant: "danger"
                        iconName: "trash"
                        text: "Delete"
                        buttonHeight: 36
                        horizontalPadding: 14
                        onClicked: {
                            vault.deleteNote(root.editingId)
                            root.closeEditor()
                        }
                    }

                    LuxuryButton {
                        Layout.fillWidth: false
                        variant: "primary"
                        iconName: "check"
                        text: "Save Note"
                        buttonHeight: 36
                        horizontalPadding: 16
                        busy: vault.busy
                        onClicked: vault.saveNote(
                            root.editingId,
                            titleField.text,
                            contentArea.text,
                            categoryField.text,
                            root.noteFavorite
                        )
                    }

                    LuxuryButton {
                        Layout.fillWidth: false
                        Layout.preferredWidth: 36
                        Layout.minimumWidth: 36
                        variant: "ghost"
                        iconName: "x"
                        buttonHeight: 36
                        horizontalPadding: 0
                        onClicked: root.closeEditor()
                    }
                }

                ScrollView {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    contentWidth: availableWidth
                    ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

                    ColumnLayout {
                        width: parent.width
                        height: Math.max(parent.height, implicitHeight)
                        spacing: 14

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 14

                            LuxuryTextField {
                                id: titleField
                                Layout.fillWidth: true
                                Layout.preferredWidth: 3
                                Layout.minimumWidth: 140
                                label: "Title"
                                placeholderText: "Give this note a clear title"
                            }

                            LuxuryTextField {
                                id: categoryField
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                Layout.minimumWidth: 110
                                Layout.maximumWidth: 240
                                label: "Category"
                                placeholderText: "General"
                                text: "General"
                            }
                        }

                        LuxuryTextArea {
                            id: contentArea
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Layout.minimumHeight: 220
                            label: "Encrypted Content"
                            placeholderText: "Write private information, recovery codes, or personal thoughts..."
                        }
                    }
                }
            }
        }
    }
}
