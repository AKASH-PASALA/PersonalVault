import QtQuick
import "../theme"

Canvas {
    id: root

    property string name: "shield"
    property color color: Theme.graphite
    property real glyphSize: 18
    property real strokeWidth: 1.65

    width: glyphSize
    height: glyphSize
    antialiasing: true

    onNameChanged: requestPaint()
    onColorChanged: requestPaint()
    onWidthChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        ctx.strokeStyle = color
        ctx.fillStyle = color
        ctx.lineWidth = strokeWidth
        ctx.lineCap = "round"
        ctx.lineJoin = "round"

        var s = Math.min(width, height) / 24.0
        ctx.save()
        ctx.scale(s, s)

        if (name === "home" || name === "dashboard") {
            ctx.beginPath()
            ctx.moveTo(4, 11)
            ctx.lineTo(12, 4)
            ctx.lineTo(20, 11)
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(6.5, 9.5)
            ctx.lineTo(6.5, 20)
            ctx.lineTo(17.5, 20)
            ctx.lineTo(17.5, 9.5)
            ctx.stroke()
        } else if (name === "shield") {
            ctx.beginPath()
            ctx.moveTo(12, 3)
            ctx.lineTo(19, 6)
            ctx.lineTo(19, 11.5)
            ctx.quadraticCurveTo(19, 17.5, 12, 21)
            ctx.quadraticCurveTo(5, 17.5, 5, 11.5)
            ctx.lineTo(5, 6)
            ctx.closePath()
            ctx.stroke()
        } else if (name === "lock") {
            ctx.beginPath()
            ctx.roundedRect(5.5, 10.5, 13, 9.5, 2.5, 2.5)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(12, 9.5, 4, Math.PI, 0, false)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(12, 15, 1.1, 0, Math.PI * 2)
            ctx.fill()
        } else if (name === "unlock") {
            ctx.beginPath()
            ctx.roundedRect(5.5, 10.5, 13, 9.5, 2.5, 2.5)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(12, 9, 4, Math.PI, -0.3, false)
            ctx.stroke()
        } else if (name === "note") {
            ctx.beginPath()
            ctx.roundedRect(5, 4, 14, 16, 2.2, 2.2)
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(8.5, 9); ctx.lineTo(15.5, 9)
            ctx.moveTo(8.5, 12.5); ctx.lineTo(15.5, 12.5)
            ctx.moveTo(8.5, 16); ctx.lineTo(12.5, 16)
            ctx.stroke()
        } else if (name === "key") {
            ctx.beginPath()
            ctx.arc(8.5, 12, 4, 0, Math.PI * 2)
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(12.5, 12); ctx.lineTo(20, 12)
            ctx.moveTo(17.5, 12); ctx.lineTo(17.5, 15.5)
            ctx.moveTo(20, 12); ctx.lineTo(20, 14.5)
            ctx.stroke()
        } else if (name === "link") {
            ctx.beginPath()
            ctx.moveTo(9.5, 14.5); ctx.lineTo(14.5, 9.5)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(15.5, 8.5, 3.8, -Math.PI * 0.75, Math.PI * 0.25)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(8.5, 15.5, 3.8, Math.PI * 0.25, Math.PI * 1.25)
            ctx.stroke()
        } else if (name === "doc") {
            ctx.beginPath()
            ctx.moveTo(6, 4); ctx.lineTo(14, 4); ctx.lineTo(18, 8); ctx.lineTo(18, 20); ctx.lineTo(6, 20); ctx.closePath()
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(14, 4); ctx.lineTo(14, 8); ctx.lineTo(18, 8)
            ctx.moveTo(9, 13); ctx.lineTo(15, 13)
            ctx.moveTo(9, 16.5); ctx.lineTo(13, 16.5)
            ctx.stroke()
        } else if (name === "photo") {
            ctx.beginPath()
            ctx.roundedRect(4, 5, 16, 14, 2.2, 2.2)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(9, 9.5, 1.5, 0, Math.PI * 2)
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(5, 16.5); ctx.lineTo(10, 12.5); ctx.lineTo(13.5, 15.5); ctx.lineTo(16.5, 13); ctx.lineTo(19.5, 16.5)
            ctx.stroke()
        } else if (name === "search") {
            ctx.beginPath()
            ctx.arc(10.5, 10.5, 6, 0, Math.PI * 2)
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(15, 15); ctx.lineTo(19.5, 19.5)
            ctx.stroke()
        } else if (name === "star") {
            ctx.beginPath()
            ctx.moveTo(12, 3.8)
            ctx.lineTo(14.5, 9.2); ctx.lineTo(20.2, 9.9)
            ctx.lineTo(16, 13.8); ctx.lineTo(17.1, 19.6)
            ctx.lineTo(12, 16.8); ctx.lineTo(6.9, 19.6)
            ctx.lineTo(8, 13.8); ctx.lineTo(3.8, 9.9)
            ctx.lineTo(9.5, 9.2); ctx.closePath()
            ctx.stroke()
        } else if (name === "star-filled") {
            ctx.beginPath()
            ctx.moveTo(12, 3.8)
            ctx.lineTo(14.5, 9.2); ctx.lineTo(20.2, 9.9)
            ctx.lineTo(16, 13.8); ctx.lineTo(17.1, 19.6)
            ctx.lineTo(12, 16.8); ctx.lineTo(6.9, 19.6)
            ctx.lineTo(8, 13.8); ctx.lineTo(3.8, 9.9)
            ctx.lineTo(9.5, 9.2); ctx.closePath()
            ctx.fill()
        } else if (name === "plus") {
            ctx.beginPath()
            ctx.moveTo(12, 5); ctx.lineTo(12, 19)
            ctx.moveTo(5, 12); ctx.lineTo(19, 12)
            ctx.stroke()
        } else if (name === "x") {
            ctx.beginPath()
            ctx.moveTo(6.5, 6.5); ctx.lineTo(17.5, 17.5)
            ctx.moveTo(17.5, 6.5); ctx.lineTo(6.5, 17.5)
            ctx.stroke()
        } else if (name === "eye" || name === "eye-off") {
            ctx.beginPath()
            ctx.moveTo(3, 12)
            ctx.quadraticCurveTo(12, 4.5, 21, 12)
            ctx.quadraticCurveTo(12, 19.5, 3, 12)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(12, 12, 2.7, 0, Math.PI * 2)
            ctx.stroke()
            if (name === "eye-off") {
                ctx.beginPath()
                ctx.moveTo(4, 4); ctx.lineTo(20, 20)
                ctx.stroke()
            }
        } else if (name === "copy") {
            ctx.beginPath()
            ctx.roundedRect(9, 9, 10, 10, 2, 2)
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(15, 9); ctx.lineTo(15, 6); ctx.lineTo(5, 6); ctx.lineTo(5, 15); ctx.lineTo(9, 15)
            ctx.stroke()
        } else if (name === "trash") {
            ctx.beginPath()
            ctx.moveTo(4.5, 7); ctx.lineTo(19.5, 7)
            ctx.moveTo(9, 7); ctx.lineTo(9, 4.5); ctx.lineTo(15, 4.5); ctx.lineTo(15, 7)
            ctx.moveTo(7, 7); ctx.lineTo(8, 19.5); ctx.lineTo(16, 19.5); ctx.lineTo(17, 7)
            ctx.stroke()
        } else if (name === "edit") {
            ctx.beginPath()
            ctx.moveTo(4.5, 19.5); ctx.lineTo(8.5, 18.5); ctx.lineTo(18.5, 8.5); ctx.lineTo(15.5, 5.5); ctx.lineTo(5.5, 15.5); ctx.closePath()
            ctx.stroke()
        } else if (name === "upload") {
            ctx.beginPath()
            ctx.moveTo(12, 15.5); ctx.lineTo(12, 5.5)
            ctx.moveTo(8, 9.5); ctx.lineTo(12, 5.5); ctx.lineTo(16, 9.5)
            ctx.moveTo(5, 18.5); ctx.lineTo(19, 18.5)
            ctx.stroke()
        } else if (name === "download") {
            ctx.beginPath()
            ctx.moveTo(12, 5); ctx.lineTo(12, 15)
            ctx.moveTo(8, 11); ctx.lineTo(12, 15); ctx.lineTo(16, 11)
            ctx.moveTo(5, 18.5); ctx.lineTo(19, 18.5)
            ctx.stroke()
        } else if (name === "refresh") {
            ctx.beginPath()
            ctx.arc(12, 12, 6.5, 0.35, Math.PI * 1.9)
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(17.5, 7); ctx.lineTo(18.5, 11); ctx.lineTo(14.5, 10.5)
            ctx.stroke()
        } else if (name === "arrow-right") {
            ctx.beginPath()
            ctx.moveTo(5, 12); ctx.lineTo(19, 12)
            ctx.moveTo(13, 6); ctx.lineTo(19, 12); ctx.lineTo(13, 18)
            ctx.stroke()
        } else if (name === "external") {
            ctx.beginPath()
            ctx.moveTo(14, 5); ctx.lineTo(19, 5); ctx.lineTo(19, 10)
            ctx.moveTo(19, 5); ctx.lineTo(10.5, 13.5)
            ctx.moveTo(10, 7); ctx.lineTo(6, 7); ctx.lineTo(6, 18); ctx.lineTo(17, 18); ctx.lineTo(17, 14)
            ctx.stroke()
        } else if (name === "check") {
            ctx.beginPath()
            ctx.moveTo(5, 12.5); ctx.lineTo(10, 17.5); ctx.lineTo(19, 7)
            ctx.stroke()
        }

        ctx.restore()
    }
}
