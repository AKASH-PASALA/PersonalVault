import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import "../theme"
import "../components"

Item {
    id: root

    property int editingId: -1
    property bool favoritesOnly: false
    property string activeCategory: ""
    property bool entryFavorite: false
    property bool generatorOpen: false
    property int genLength: 20
    property bool genUpper: true
    property bool genLower: true
    property bool genDigits: true
    property bool genSymbols: true
    property bool genNoAmbiguous: false

    function openNewCredential() {
        editingId = 0
        siteField.text = ""
        urlField.text = ""
        userField.text = ""
        secretField.text = ""
        notesArea.text = ""
        catField.text = "General"
        entryFavorite = false
        secretField.showPassword = false
        siteField.forceInputFocus()
    }

    function closeEditor() {
        editingId = -1
        siteField.text = ""
        urlField.text = ""
        userField.text = ""
        secretField.text = ""
        notesArea.text = ""
        catField.text = "General"
        entryFavorite = false
        secretField.showPassword = false
        vault.clearSelectedPassword()
    }

    function applyFilter() {
        vault.loadPasswords(searchField.text, activeCategory, favoritesOnly)
    }

    function requestGenerate() {
        vault.generateStrongPassword(
            root.genLength,
            root.genUpper,
            root.genLower,
            root.genDigits,
            root.genSymbols,
            root.genNoAmbiguous
        )
    }

    Connections {
        target: vault
        function onSelectedPasswordChanged() {
            var p = vault.selectedPassword
            if (p && p.id) {
                root.editingId = p.id
                siteField.text = p.website_name || ""
                urlField.text = p.website_url || ""
                userField.text = p.username || ""
                secretField.text = p.password || ""
                notesArea.text = p.notes || ""
                catField.text = p.category || "General"
                entryFavorite = Boolean(p.is_favorite)
                secretField.showPassword = false
            }
        }
        function onPasswordSaved() {
            root.closeEditor()
            searchField.text = ""
            root.activeCategory = ""
            root.favoritesOnly = false
        }
        function onPasswordCategoriesChanged() {
            if (root.activeCategory !== "" && vault.passwordCategories.indexOf(root.activeCategory) === -1) {
                root.activeCategory = ""
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: root.width < 1100 ? 20 : 28
        spacing: root.width < 1100 ? 16 : 22

        // ── Left Masked Credentials List (Fixed responsive width) ────────────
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
                    placeholderText: "Search websites or usernames..."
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
                    onClicked: root.openNewCredential()
                }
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
                Repeater {
                    model: vault.passwordCategories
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
                    visible: vault.passwords.length === 0
                    anchors.centerIn: parent
                    width: Math.max(0, parent.width - 24)
                    spacing: 8

                    IconGlyph {
                        Layout.alignment: Qt.AlignHCenter
                        name: "key"
                        glyphSize: 28
                        color: Theme.champagne
                    }
                    Text {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: "No credentials stored yet."
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textBody
                        color: Theme.graphiteMuted
                    }
                }

                ListView {
                    visible: vault.passwords.length > 0
                    anchors.fill: parent
                    model: vault.passwords
                    spacing: 10
                    clip: true

                    delegate: LuxuryCard {
                        width: ListView.view.width
                        height: 82
                        padding: 14
                        radius: Theme.radiusMd
                        interactive: true
                        hoverLift: true
                        clipContent: true
                        selected: root.editingId === modelData.id
                        shadowBlur: 0.25
                        shadowOffsetY: 4
                        onClicked: vault.selectPassword(modelData.id)

                        RowLayout {
                            anchors.fill: parent
                            spacing: 12

                            Rectangle {
                                Layout.preferredWidth: 40
                                Layout.preferredHeight: 40
                                radius: 12
                                color: Theme.ivoryBg
                                border.width: 1
                                border.color: Theme.borderSoft
                                Text {
                                    anchors.centerIn: parent
                                    text: (modelData.website_name || "?").charAt(0).toUpperCase()
                                    font.family: Theme.fontDisplay
                                    font.pixelSize: 16
                                    font.weight: Font.DemiBold
                                    color: Theme.graphite
                                }
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                Layout.minimumWidth: 0
                                spacing: 2

                                RowLayout {
                                    Layout.fillWidth: true
                                    Text {
                                        text: modelData.website_name || ""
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
                                        glyphSize: 12
                                        color: Theme.accentRed
                                    }
                                }
                                Text {
                                    text: modelData.username || ""
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.textSmall
                                    color: Theme.graphiteMuted
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                    Layout.minimumWidth: 0
                                }
                                Text {
                                    text: "••••••••••••   ·   " + (modelData.category || "General")
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 10
                                    color: Theme.graphiteSubtle
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }
                            }
                        }
                    }
                }
            }
        }

        // ── Right Credential Detail / Editor Card ────────────────────────────
        LuxuryCard {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 320
            padding: root.width < 1100 ? 22 : 28
            radius: Theme.radiusXl
            clipContent: true

            // Empty placeholder state (bounded & wrapped safely at all sizes)
            Item {
                visible: root.editingId < 0
                anchors.fill: parent

                ColumnLayout {
                    anchors.centerIn: parent
                    width: Math.min(parent.width, 490)
                    spacing: 14

                    IconGlyph {
                        Layout.alignment: Qt.AlignHCenter
                        name: "key"
                        glyphSize: 40
                        color: Theme.champagne
                    }
                    Text {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: "Passwords remain masked until selected."
                        font.family: Theme.fontDisplay
                        font.pixelSize: 20
                        font.weight: Font.DemiBold
                        color: Theme.graphite
                    }
                    Text {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: "Only the selected entry is decrypted on demand via your active session."
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.textSmall + 1
                        color: Theme.graphiteSubtle
                    }

                    Flow {
                        Layout.alignment: Qt.AlignHCenter
                        Layout.maximumWidth: parent.width
                        Layout.topMargin: 4
                        spacing: 12

                        LuxuryButton {
                            text: "Add Credential"
                            iconName: "plus"
                            variant: "primary"
                            onClicked: root.openNewCredential()
                        }
                        LuxuryButton {
                            text: "Generate Password"
                            iconName: "refresh"
                            variant: "secondary"
                            onClicked: {
                                root.generatorOpen = true
                                root.requestGenerate()
                            }
                        }
                    }
                }
            }

            // Active credential editor
            ColumnLayout {
                visible: root.editingId >= 0
                anchors.fill: parent
                spacing: 14

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10

                    Text {
                        text: root.editingId > 0 ? "CREDENTIAL DETAIL" : "NEW CREDENTIAL"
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
                        variant: root.entryFavorite ? "danger" : "secondary"
                        iconName: root.entryFavorite ? "star-filled" : "star"
                        buttonHeight: 36
                        horizontalPadding: 12
                        onClicked: root.entryFavorite = !root.entryFavorite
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
                            vault.deletePassword(root.editingId)
                            root.closeEditor()
                        }
                    }

                    LuxuryButton {
                        Layout.fillWidth: false
                        variant: "primary"
                        iconName: "check"
                        text: "Save"
                        buttonHeight: 36
                        horizontalPadding: 16
                        busy: vault.busy
                        onClicked: vault.savePassword(
                            root.editingId,
                            siteField.text,
                            urlField.text,
                            userField.text,
                            secretField.text,
                            notesArea.text,
                            catField.text,
                            root.entryFavorite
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
                            spacing: 12

                            LuxuryTextField {
                                id: siteField
                                Layout.fillWidth: true
                                Layout.preferredWidth: 3
                                Layout.minimumWidth: 140
                                label: "Website / Service"
                                placeholderText: "e.g., Banking Portal"
                            }
                            LuxuryTextField {
                                id: catField
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                Layout.minimumWidth: 110
                                Layout.maximumWidth: 240
                                label: "Category"
                                placeholderText: "General"
                                text: "General"
                            }
                        }

                        LuxuryTextField {
                            id: urlField
                            Layout.fillWidth: true
                            Layout.minimumWidth: 0
                            label: "Website URL (https://)"
                            placeholderText: "https://example.com"
                            leadingIcon: "link"
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            LuxuryTextField {
                                id: userField
                                Layout.fillWidth: true
                                Layout.minimumWidth: 0
                                label: "Username / Email"
                                placeholderText: "name@example.com"
                            }
                            LuxuryButton {
                                Layout.fillWidth: false
                                Layout.preferredWidth: 44
                                Layout.minimumWidth: 44
                                Layout.alignment: Qt.AlignBottom
                                variant: "secondary"
                                iconName: "copy"
                                horizontalPadding: 0
                                buttonHeight: 44
                                onClicked: vault.copyToClipboard(userField.text)
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            LuxuryTextField {
                                id: secretField
                                Layout.fillWidth: true
                                Layout.minimumWidth: 0
                                label: "Password"
                                placeholderText: "Enter or generate a strong password"
                                passwordMode: true
                            }
                            LuxuryButton {
                                Layout.fillWidth: false
                                Layout.preferredWidth: 44
                                Layout.minimumWidth: 44
                                Layout.alignment: Qt.AlignBottom
                                variant: "secondary"
                                iconName: "copy"
                                horizontalPadding: 0
                                buttonHeight: 44
                                onClicked: vault.copyToClipboard(secretField.text)
                            }
                            LuxuryButton {
                                Layout.fillWidth: false
                                Layout.alignment: Qt.AlignBottom
                                variant: "secondary"
                                text: "Generate"
                                iconName: "refresh"
                                horizontalPadding: 14
                                buttonHeight: 44
                                onClicked: {
                                    root.generatorOpen = true
                                    root.requestGenerate()
                                }
                            }
                        }

                        LuxuryTextArea {
                            id: notesArea
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Layout.minimumHeight: 150
                            label: "Encrypted Notes"
                            placeholderText: "Security hints, recovery notes, or account details..."
                        }
                    }
                }
            }
        }
    }

    // ── Precision CSPRNG Password Generator Modal ────────────────────────────
    VaultModal {
        opened: root.generatorOpen
        title: "Password Generator"
        subtitle: "Cryptographically random credentials via backend secrets module"
        modalWidth: 480
        modalHeight: 430
        onClosed: root.generatorOpen = false

        ScrollView {
            anchors.fill: parent
            clip: true
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

            ColumnLayout {
                width: parent.width
                spacing: 16

                LuxuryCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 76
                    padding: 16
                    radius: Theme.radiusMd
                    surfaceColor: Theme.recessedField
                    shadowBlur: 0.15
                    shadowOffsetY: 2
                    clipContent: true

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 4
                        Text {
                            text: vault.generatedPassword.password || "Click Regenerate"
                            font.family: "Consolas"
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                            color: Theme.graphite
                            elide: Text.ElideMiddle
                            Layout.fillWidth: true
                        }
                        Text {
                            text: vault.generatedPassword.entropy_bits
                                  ? (vault.generatedPassword.entropy_bits + " bits  ·  " + String(vault.generatedPassword.strength || "").replace("_", " ").toUpperCase())
                                  : "Ready"
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textCaption
                            font.weight: Font.DemiBold
                            font.letterSpacing: 1.0
                            color: Theme.accentRed
                        }
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: "LENGTH"
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textCaption
                            font.weight: Font.DemiBold
                            font.letterSpacing: 1.1
                            color: Theme.graphiteMuted
                            Layout.fillWidth: true
                        }
                        Text {
                            text: root.genLength + " chars"
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textSmall
                            font.weight: Font.DemiBold
                            color: Theme.graphite
                        }
                    }

                    Slider {
                        Layout.fillWidth: true
                        from: 12
                        to: 64
                        stepSize: 1
                        value: root.genLength
                        onValueChanged: root.genLength = Math.round(value)
                        onPressedChanged: if (!pressed) root.requestGenerate()
                    }
                }

                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    CategoryChip { text: "A–Z"; active: root.genUpper; onClicked: { root.genUpper = !root.genUpper; root.requestGenerate() } }
                    CategoryChip { text: "a–z"; active: root.genLower; onClicked: { root.genLower = !root.genLower; root.requestGenerate() } }
                    CategoryChip { text: "0–9"; active: root.genDigits; onClicked: { root.genDigits = !root.genDigits; root.requestGenerate() } }
                    CategoryChip { text: "!@#"; active: root.genSymbols; onClicked: { root.genSymbols = !root.genSymbols; root.requestGenerate() } }
                    CategoryChip { text: "No Ambiguous"; active: root.genNoAmbiguous; onClicked: { root.genNoAmbiguous = !root.genNoAmbiguous; root.requestGenerate() } }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: 6
                    spacing: 10
                    LuxuryButton {
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        variant: "secondary"
                        text: "Regenerate"
                        iconName: "refresh"
                        onClicked: root.requestGenerate()
                    }
                    LuxuryButton {
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        variant: "primary"
                        text: "Use Password"
                        iconName: "check"
                        onClicked: {
                            if (vault.generatedPassword.password) {
                                if (root.editingId < 0) root.openNewCredential()
                                secretField.text = vault.generatedPassword.password
                                vault.copyToClipboard(vault.generatedPassword.password)
                                root.generatorOpen = false
                            }
                        }
                    }
                }
            }
        }
    }
}
