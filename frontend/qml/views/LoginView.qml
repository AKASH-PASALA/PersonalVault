import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

Item {
    id: root

    property string errorMessage: ""
    property int lockoutTimerSeconds: 0
    property bool awaitingDoorTransition: false

    signal unlockedReady()

    function triggerUnlockSuccess() {
        errorMessage = ""
        awaitingDoorTransition = true
        vault3d.playUnlockAnimation()
    }

    function triggerUnlockError(message, retrySeconds) {
        awaitingDoorTransition = false
        errorMessage = message
        lockoutTimerSeconds = retrySeconds || 0
        vault3d.playErrorShake()
    }

    function resetView() {
        awaitingDoorTransition = false
        errorMessage = ""
        passwordField.text = ""
        confirmField.text = ""
        vault3d.resetClosed()
        passwordField.forceInputFocus()
    }

    function submitAuth() {
        errorMessage = ""
        if (!vault.initialized) {
            vault.setupVault(passwordField.text, confirmField.text)
        } else {
            vault.unlockVault(passwordField.text)
        }
    }

    Timer {
        interval: 1000
        repeat: true
        running: root.lockoutTimerSeconds > 0
        onTriggered: {
            root.lockoutTimerSeconds = Math.max(0, root.lockoutTimerSeconds - 1)
            if (root.lockoutTimerSeconds === 0) {
                root.errorMessage = ""
                vault.checkStatus()
            }
        }
    }

    // Warm ivory architectural backdrop with whisper-subtle gradient
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#F7F5F0" }
            GradientStop { position: 0.6; color: Theme.ivoryBg }
            GradientStop { position: 1.0; color: "#ECE7DD" }
        }
    }

    // Minimalist hairline vertical axis divider inspired by automotive studio layout
    Rectangle {
        width: 1
        color: Theme.borderSoft
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.topMargin: 48
        anchors.bottomMargin: 48
        x: Math.round(parent.width * 0.56)
        opacity: 0.75
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 44
        spacing: 40

        // ── Left Showroom Stage: Animated 3D Vault Object ───────────────────
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredWidth: 56

            // Minimal brand wordmark (zero trademarks)
            Row {
                anchors.top: parent.top
                anchors.left: parent.left
                spacing: 12

                Rectangle {
                    width: 4
                    height: 22
                    radius: 2
                    color: Theme.accentRed
                    anchors.verticalCenter: parent.verticalCenter
                }

                Text {
                    text: "PERSONALVAULT"
                    font.family: Theme.fontDisplay
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                    font.letterSpacing: 3.4
                    color: Theme.graphite
                    anchors.verticalCenter: parent.verticalCenter
                }
            }

            // Live 3D Precision Vault Centerpiece
            VaultObject3D {
                id: vault3d
                anchors.fill: parent
                anchors.topMargin: 44
                anchors.bottomMargin: 66
                onOpenAnimationFinished: {
                    if (root.awaitingDoorTransition) {
                        root.awaitingDoorTransition = false
                        root.unlockedReady()
                    }
                }
            }

            // Understated technical specification strip
            Row {
                anchors.bottom: parent.bottom
                anchors.left: parent.left
                spacing: 16

                Text {
                    text: "AES-256-GCM"
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.textCaption
                    font.weight: Font.DemiBold
                    font.letterSpacing: 1.4
                    color: Theme.graphiteSubtle
                }
                Rectangle { width: 3; height: 3; radius: 1.5; color: Theme.champagne; anchors.verticalCenter: parent.verticalCenter }
                Text {
                    text: "ARGON2ID KDF"
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.textCaption
                    font.weight: Font.DemiBold
                    font.letterSpacing: 1.4
                    color: Theme.graphiteSubtle
                }
                Rectangle { width: 3; height: 3; radius: 1.5; color: Theme.champagne; anchors.verticalCenter: parent.verticalCenter }
                Text {
                    text: "LOCAL OFFLINE VAULT"
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.textCaption
                    font.weight: Font.DemiBold
                    font.letterSpacing: 1.4
                    color: Theme.graphiteSubtle
                }
            }
        }

        // ── Right Panel: Floating Pearl Glass Access Card ────────────────────
        Item {
            Layout.fillHeight: true
            Layout.preferredWidth: 44
            Layout.minimumWidth: 380

            LuxuryCard {
                id: authCard
                width: Math.min(430, parent.width)
                anchors.centerIn: parent
                radius: Theme.radiusXl
                glassEffect: true
                padding: 36
                shadowBlur: 0.52
                shadowOffsetY: 14

                opacity: 0
                transform: Translate { id: cardSlide; y: 24 }

                Component.onCompleted: {
                    enterAnim.start()
                    passwordField.forceInputFocus()
                }

                ParallelAnimation {
                    id: enterAnim
                    NumberAnimation { target: authCard; property: "opacity"; from: 0; to: 1; duration: 540; easing.type: Easing.OutCubic }
                    NumberAnimation { target: cardSlide; property: "y"; from: 24; to: 0; duration: 600; easing.type: Easing.OutQuint }
                }

                ColumnLayout {
                    width: parent.width
                    spacing: 22

                    // Subtle status pill
                    RowLayout {
                        spacing: 8
                        Rectangle {
                            width: 7
                            height: 7
                            radius: 3.5
                            color: vault.backendOnline ? Theme.successText : Theme.accentRed
                        }
                        Text {
                            text: vault.backendOnline
                                  ? (vault.initialized ? "VAULT LOCKED  ·  READY" : "FIRST-TIME INITIALIZATION")
                                  : "BACKEND OFFLINE"
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textCaption
                            font.weight: Font.DemiBold
                            font.letterSpacing: 1.3
                            color: vault.backendOnline ? Theme.graphiteMuted : Theme.errorText
                        }
                        Item { Layout.fillWidth: true }
                        Rectangle {
                            visible: !vault.backendOnline
                            width: 26
                            height: 26
                            radius: 13
                            color: retryMouse.containsMouse ? Theme.ivoryBg : "transparent"
                            IconGlyph {
                                anchors.centerIn: parent
                                name: "refresh"
                                glyphSize: 13
                                color: Theme.graphiteMuted
                            }
                            MouseArea {
                                id: retryMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: vault.checkStatus()
                            }
                        }
                    }

                    // Heading
                    ColumnLayout {
                        spacing: 6
                        Text {
                            text: vault.initialized ? "Unlock your vault." : "Create master key."
                            font.family: Theme.fontDisplay
                            font.pixelSize: 28
                            font.weight: Font.DemiBold
                            color: Theme.graphite
                        }
                        Text {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            text: vault.initialized
                                  ? "Enter your master password to derive your session key and access encrypted records."
                                  : "Choose a strong master password (min. 12 characters). It is never stored or recoverable."
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textSmall + 1
                            color: Theme.graphiteMuted
                            lineHeight: 1.35
                        }
                    }

                    // Inputs
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 14

                        LuxuryTextField {
                            id: passwordField
                            Layout.fillWidth: true
                            label: "Master Password"
                            placeholderText: vault.initialized ? "Enter master password" : "Minimum 12 characters"
                            leadingIcon: "lock"
                            passwordMode: true
                            onAccepted: {
                                if (vault.initialized) {
                                    root.submitAuth()
                                } else {
                                    confirmField.forceInputFocus()
                                }
                            }
                        }

                        LuxuryTextField {
                            id: confirmField
                            visible: !vault.initialized
                            Layout.fillWidth: true
                            label: "Confirm Master Password"
                            placeholderText: "Re-enter master password"
                            leadingIcon: "shield"
                            passwordMode: true
                            onAccepted: root.submitAuth()
                        }
                    }

                    // Error / Lockout banner
                    Rectangle {
                        visible: root.errorMessage !== "" || root.lockoutTimerSeconds > 0 || !vault.backendOnline
                        Layout.fillWidth: true
                        implicitHeight: errText.implicitHeight + 20
                        radius: Theme.radiusSm
                        color: Theme.errorBg
                        border.width: 1
                        border.color: "#E4C2C4"

                        Text {
                            id: errText
                            anchors.fill: parent
                            anchors.margins: 10
                            wrapMode: Text.WordWrap
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textSmall
                            color: Theme.errorText
                            text: {
                                if (!vault.backendOnline)
                                    return vault.statusMessage || "Start the FastAPI backend on http://127.0.0.1:8000 to continue."
                                if (root.lockoutTimerSeconds > 0)
                                    return "Too many failed attempts. Please wait " + root.lockoutTimerSeconds + "s before retrying."
                                return root.errorMessage
                            }
                        }
                    }

                    // Primary red CTA button
                    LuxuryButton {
                        Layout.fillWidth: true
                        buttonHeight: 46
                        variant: "primary"
                        text: vault.initialized ? "Unlock Vault" : "Initialize & Unlock"
                        iconName: vault.initialized ? "unlock" : "shield"
                        busy: vault.busy || root.awaitingDoorTransition
                        enabledState: vault.backendOnline && root.lockoutTimerSeconds === 0
                        onClicked: root.submitAuth()
                    }

                    // Subtle metallic footer hairline
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.borderSoft }
                        Text {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: "Zero cloud sync  ·  Keys wiped from memory on lock"
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.textCaption + 1
                            color: Theme.graphiteSubtle
                        }
                    }
                }
            }
        }
    }
}
