import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root
    property var items: []
    property real expiresAt: 0
    property real animPhase: 0

    function loadState(raw) {
        if (!raw || raw.trim() === "") {
            root.items = []
            root.expiresAt = 0
            return
        }
        try {
            const d = JSON.parse(raw)
            const exp = Number(d.expiresAt || 0)
            if (exp > 0 && Date.now() > exp) {
                root.items = []
                root.expiresAt = 0
            } else {
                root.items = Array.isArray(d.items) ? d.items : []
                root.expiresAt = exp
            }
        } catch (e) {
            root.items = []
            root.expiresAt = 0
        }
    }

    FileView {
        id: stateFile
        path: "/tmp/omarchy-glide-overlay.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: root.loadState(text())
        onLoadFailed: {
            root.items = []
            root.expiresAt = 0
        }
    }

    // Poll state file
    Timer {
        interval: 120
        running: true
        repeat: true
        onTriggered: {
            if (root.expiresAt > 0 && Date.now() > root.expiresAt) {
                root.items = []
                root.expiresAt = 0
            }
            stateFile.reload()
        }
    }

    // Smooth 60fps animation clock when drawings are visible
    Timer {
        interval: 16
        running: root.items.length > 0
        repeat: true
        onTriggered: {
            root.animPhase = (root.animPhase + 0.04) % (Math.PI * 200)
        }
    }

    Variants {
        model: Quickshell.screens
        PanelWindow {
            required property var modelData
            screen: modelData
            anchors { top: true; bottom: true; left: true; right: true }
            color: "transparent"
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            mask: Region {}
            visible: root.items.length > 0 || canvas.opacity > 0.01



            Canvas {
                id: canvas
                anchors.fill: parent
                opacity: root.items.length > 0 ? 1.0 : 0.0
                Behavior on opacity { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }

                onPaint: {
                    const ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    const now = Date.now()
                    const phase = root.animPhase
                    const pulse = 0.5 + 0.5 * Math.sin(phase * 1.4)
                    const accent = "#ff7034"

                    for (let i = 0; i < root.items.length; i++) {
                        const it = root.items[i]
                        const t = it.type || "box"
                        const color = it.color || accent
                        const label = it.label || ""
                        const badge = it.badge !== undefined ? String(it.badge) : ""

                        if (t === "ripple") {
                            const x = Number(it.x || 0)
                            const y = Number(it.y || 0)
                            const born = Number(it.born || now)
                            const age = Math.min(1.0, Math.max(0.0, (now - born) / 700.0))
                            if (age < 1.0) {
                                const ease = 1 - Math.pow(1 - age, 3)
                                const r1 = 10 + ease * 52
                                const r2 = 6 + ease * 28
                                ctx.strokeStyle = `rgba(255, 112, 52, ${(1 - age) * 0.9})`
                                ctx.lineWidth = 3 * (1 - age * 0.6)
                                ctx.beginPath(); ctx.arc(x, y, r1, 0, Math.PI * 2); ctx.stroke()
                                ctx.fillStyle = `rgba(255, 138, 76, ${(1 - age) * 0.25})`
                                ctx.beginPath(); ctx.arc(x, y, r2, 0, Math.PI * 2); ctx.fill()
                                ctx.fillStyle = `rgba(255, 255, 255, ${(1 - age) * 0.95})`
                                ctx.beginPath(); ctx.arc(x, y, 5, 0, Math.PI * 2); ctx.fill()
                            }
                        } else if (t === "box") {
                            const x = Number(it.x || 0)
                            const y = Number(it.y || 0)
                            const w = Number(it.w || 140)
                            const h = Number(it.h || 64)
                            const r = 12
                            const c = Math.min(22, w * 0.25, h * 0.25)

                            // Breathing translucent glow
                            ctx.fillStyle = `rgba(255, 112, 52, ${0.06 + pulse * 0.06})`
                            ctx.beginPath()
                            ctx.roundedRect(x, y, w, h, r, r)
                            ctx.fill()

                            // Soft halo border
                            ctx.strokeStyle = `rgba(255, 112, 52, ${0.28 + pulse * 0.28})`
                            ctx.lineWidth = 1.5
                            ctx.stroke()

                            // Crisp animated corner brackets
                            ctx.strokeStyle = color
                            ctx.lineWidth = 3.5
                            ctx.lineCap = "round"
                            ctx.beginPath()
                            ctx.moveTo(x, y + c); ctx.lineTo(x, y); ctx.lineTo(x + c, y)
                            ctx.moveTo(x + w - c, y); ctx.lineTo(x + w, y); ctx.lineTo(x + w, y + c)
                            ctx.moveTo(x, y + h - c); ctx.lineTo(x, y + h); ctx.lineTo(x + c, y + h)
                            ctx.moveTo(x + w - c, y + h); ctx.lineTo(x + w, y + h); ctx.lineTo(x + w, y + h - c)
                            ctx.stroke()

                            if (badge !== "") {
                                ctx.fillStyle = "#0e0f14"
                                ctx.beginPath(); ctx.arc(x, y, 15, 0, Math.PI * 2); ctx.fill()
                                ctx.fillStyle = color
                                ctx.beginPath(); ctx.arc(x, y, 12.5, 0, Math.PI * 2); ctx.fill()
                                ctx.fillStyle = "#ffffff"
                                ctx.font = "bold 12px sans-serif"
                                ctx.textAlign = "center"; ctx.textBaseline = "middle"
                                ctx.fillText(badge, x, y + 0.5)
                            }
                            if (label !== "") {
                                ctx.font = "600 13px sans-serif"
                                const tw = ctx.measureText(label).width + 22
                                const lx = x + (badge !== "" ? 22 : 0)
                                const ly = Math.max(10, y - 34)
                                ctx.fillStyle = "rgba(15, 16, 22, 0.94)"
                                ctx.strokeStyle = `rgba(255, 112, 52, ${0.7 + pulse * 0.3})`
                                ctx.lineWidth = 1.5
                                ctx.beginPath(); ctx.roundedRect(lx, ly, tw, 26, 9, 9); ctx.fill(); ctx.stroke()
                                ctx.fillStyle = "#f4f5f8"
                                ctx.textAlign = "left"; ctx.textBaseline = "middle"
                                ctx.fillText(label, lx + 11, ly + 13)
                            }
                        } else if (t === "point") {
                            const x = Number(it.x || 0)
                            const y = Number(it.y || 0)
                            const haloR = 18 + pulse * 10
                            ctx.fillStyle = `rgba(255, 112, 52, ${0.14 + pulse * 0.12})`
                            ctx.beginPath(); ctx.arc(x, y, haloR, 0, Math.PI * 2); ctx.fill()
                            ctx.strokeStyle = `rgba(255, 112, 52, ${0.45 + pulse * 0.45})`
                            ctx.lineWidth = 1.5
                            ctx.stroke()
                            ctx.fillStyle = "#ffffff"
                            ctx.beginPath(); ctx.arc(x, y, 8.5, 0, Math.PI * 2); ctx.fill()
                            ctx.fillStyle = color
                            ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill()
                            if (label !== "") {
                                ctx.font = "600 13px sans-serif"
                                const tw = ctx.measureText(label).width + 22
                                const lx = x + 22
                                const ly = y - 13
                                ctx.fillStyle = "rgba(15, 16, 22, 0.94)"
                                ctx.strokeStyle = `rgba(255, 112, 52, ${0.7 + pulse * 0.3})`
                                ctx.lineWidth = 1.5
                                ctx.beginPath(); ctx.roundedRect(lx, ly, tw, 26, 9, 9); ctx.fill(); ctx.stroke()
                                ctx.fillStyle = "#f4f5f8"
                                ctx.textAlign = "left"; ctx.textBaseline = "middle"
                                ctx.fillText(label, lx + 11, ly + 13)
                            }
                        } else if (t === "arrow") {
                            const x1 = Number(it.x1 || 0), y1 = Number(it.y1 || 0)
                            const x2 = Number(it.x2 || 0), y2 = Number(it.y2 || 0)
                            const ang = Math.atan2(y2 - y1, x2 - x1)
                            // Flowing dashed beam
                            ctx.save()
                            ctx.strokeStyle = "rgba(15, 16, 22, 0.55)"
                            ctx.lineWidth = 6; ctx.lineCap = "round"
                            ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke()

                            ctx.strokeStyle = color
                            ctx.lineWidth = 3
                            ctx.setLineDash([12, 8])
                            ctx.lineDashOffset = -phase * 14
                            ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke()
                            ctx.restore()

                            const hl = 15
                            ctx.fillStyle = color
                            ctx.beginPath()
                            ctx.moveTo(x2, y2)
                            ctx.lineTo(x2 - hl * Math.cos(ang - Math.PI / 6), y2 - hl * Math.sin(ang - Math.PI / 6))
                            ctx.lineTo(x2 - hl * Math.cos(ang + Math.PI / 6), y2 - hl * Math.sin(ang + Math.PI / 6))
                            ctx.closePath(); ctx.fill()
                        }
                    }
                }
            }

            Connections {
                target: root
                function onItemsChanged() { canvas.requestPaint() }
                function onAnimPhaseChanged() { canvas.requestPaint() }
            }
        }
    }
}
