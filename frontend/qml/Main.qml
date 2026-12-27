import QtQuick
import QtQuick.Controls
import "theme"
import "components"
import "views"

ApplicationWindow {
    id: window

    width: 1340
    height: 840
    minimumWidth: 1040
    minimumHeight: 680
    visible: true
    title: "PersonalVault"
    color: Theme.ivoryBg

    property bool showDashboard: false

    Connections {
        target: vault
        function onUnlockSucceeded() {
            loginView.triggerUnlockSuccess()
        }
        function onUnlockFailed(message, retryAfter) {
            loginView.triggerUnlockError(message, retryAfter)
        }
        function onVaultLocked(reason) {
            window.showDashboard = false
            loginView.resetView()
            if (reason) toast.show(reason, "info")
        }
        function onToastRequested(message, level) {
            toast.show(message, level)
        }
    }

    // ── Login & 3D Vault Opening Screen ──────────────────────────────────────
    LoginView {
        id: loginView
        anchors.fill: parent
        visible: opacity > 0.01
        opacity: window.showDashboard ? 0.0 : 1.0
        scale: window.showDashboard ? 1.03 : 1.0
        Behavior on opacity { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
        Behavior on scale { NumberAnimation { duration: 460; easing.type: Easing.OutQuint } }
        onUnlockedReady: window.showDashboard = true
    }

    // ── Main Luxury Application Shell ────────────────────────────────────────
    AppShell {
        id: appShell
        anchors.fill: parent
        visible: opacity > 0.01
        opacity: window.showDashboard ? 1.0 : 0.0
        Behavior on opacity { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
    }

    // ── Floating Toast Notification Pill ─────────────────────────────────────
    ToastBanner {
        id: toast
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: 28
        anchors.bottomMargin: 28
        z: 120
    }
}
