import QtQuick
import "../theme"

Canvas {
    id: root

    property real ringSize: 24
    property color strokeColor: Theme.accentRed
    property color trackColor: Theme.champagneLight
    property real lineWidth: 2.0
    property real sweepAngle: 0

    width: ringSize
    height: ringSize
    antialiasing: true

    RotationAnimator on rotation {
        from: 0
        to: 360
        duration: 1050
        loops: Animation.Infinite
        running: root.visible
    }

    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        var cx = width / 2
        var cy = height / 2
        var r = Math.min(cx, cy) - lineWidth

        // Subtle champagne track ring
        ctx.beginPath()
        ctx.lineWidth = lineWidth
        ctx.strokeStyle = trackColor
        ctx.arc(cx, cy, r, 0, Math.PI * 2)
        ctx.stroke()

        // Precision sweeping red arc
        ctx.beginPath()
        ctx.lineWidth = lineWidth
        ctx.lineCap = "round"
        ctx.strokeStyle = strokeColor
        ctx.arc(cx, cy, r, -Math.PI / 2, Math.PI * 0.25)
        ctx.stroke()
    }
}
