pragma Singleton
import QtQuick

QtObject {
    // ── Core Luxury Automotive Palette (Light Theme Only) ────────────────────
    readonly property color ivoryBg:         "#F4F1EA"
    readonly property color ivoryDeep:       "#ECE7DD"
    readonly property color pearlSurface:    "#FFFFFF"
    readonly property color glassSurface:    Qt.rgba(1.0, 1.0, 1.0, 0.84)
    readonly property color glassHighlight:  Qt.rgba(1.0, 1.0, 1.0, 0.94)
    readonly property color recessedField:   "#FAF8F4"

    readonly property color accentRed:       "#B3262D"
    readonly property color accentRedHover:  "#981F25"
    readonly property color accentRedPress:  "#7E191E"
    readonly property color accentRedSoft:   "#F6E9EA"

    readonly property color champagne:       "#C7C5BE"
    readonly property color champagneLight:  "#DFDDD7"
    readonly property color champagneDark:   "#8C8980"

    readonly property color graphite:        "#252525"
    readonly property color graphiteMuted:   "#5F5C56"
    readonly property color graphiteSubtle:  "#8C8880"

    readonly property color borderSoft:      "#E5E1D9"
    readonly property color borderMetallic:  "#D5D1C8"

    // Subtle natural warm shadows
    readonly property color shadowColor:     "#1E2A261E"
    readonly property color shadowStrong:    "#282A261E"
    readonly property color scrimColor:      Qt.rgba(0.94, 0.92, 0.89, 0.72)

    // Semantic feedback (muted luxury tones)
    readonly property color successText:     "#2C5E44"
    readonly property color successBg:       "#EBF3EE"
    readonly property color errorText:       "#9A1E24"
    readonly property color errorBg:         "#F9ECEC"
    readonly property color infoBg:          "#F0EDE6"

    // ── Radii & Spacing ──────────────────────────────────────────────────────
    readonly property int radiusXs:          6
    readonly property int radiusSm:          10
    readonly property int radiusMd:          14
    readonly property int radiusLg:          20
    readonly property int radiusXl:          26

    readonly property int spaceXs:           6
    readonly property int spaceSm:           12
    readonly property int spaceMd:           18
    readonly property int spaceLg:           26
    readonly property int spaceXl:           38

    // ── Typography ───────────────────────────────────────────────────────────
    readonly property string fontFamily:     "Segoe UI Variable Text"
    readonly property string fontDisplay:    "Segoe UI Variable Display"

    readonly property int textDisplay:       32
    readonly property int textTitle:         24
    readonly property int textSubtitle:      16
    readonly property int textBody:          13
    readonly property int textSmall:         12
    readonly property int textCaption:       10

    // ── Motion Timings ───────────────────────────────────────────────────────
    readonly property int animFast:          140
    readonly property int animNormal:        260
    readonly property int animSlow:          480
    readonly property int animVaultDoor:     950
}
