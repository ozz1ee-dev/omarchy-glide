import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root
    property bool busy: false
    property string prevClip: ""
    property real snakePhase: 0
    property bool lightBg: false

    Process {
        id: bgProc
        running: true
        command: ["python3", Quickshell.env("HOME") + "/Projects/omarchy-glide/check_bg.py"]
        stdout: StdioCollector {
            onStreamFinished: root.lightBg = (text.trim() === "light")
        }
    }

    Timer {
        interval: 600
        repeat: true
        running: !root.busy
        onTriggered: { if (!bgProc.running) bgProc.running = true }
    }

    Timer {
        interval: 16
        repeat: true
        running: root.busy
        onTriggered: {
            root.snakePhase = (root.snakePhase + 0.018) % 1.0
            snakeCanvas.requestPaint()
        }
    }

    Timer {
        id: autoSubmit
        interval: 1200
        repeat: false
        onTriggered: {
            const q = hiddenInput.text.trim()
            if (!q || root.busy) return
            root.busy = true
            agentProc.command = ["omarchy-glide", "ask", q]
            agentProc.running = true
        }
    }

    Process {
        id: saveClip
        running: true
        command: ["sh", "-c", "wl-paste --no-newline 2>/dev/null || true"]
        stdout: StdioCollector { onStreamFinished: root.prevClip = text.trim() }
    }

    Process {
        id: clipCheck
        command: ["sh", "-c", "wl-paste --no-newline 2>/dev/null || true"]
        stdout: StdioCollector {
            onStreamFinished: {
                const cur = text.trim()
                if (!root.busy && hiddenInput.text.trim() === "" && cur !== "" && cur !== root.prevClip) {
                    root.prevClip = cur
                    root.busy = true
                    agentProc.command = ["omarchy-glide", "ask", cur]
                    agentProc.running = true
                }
            }
        }
    }

    Timer {
        id: clipFallbackTimer
        interval: 2200
        repeat: false
        onTriggered: {
            if (!root.busy && hiddenInput.text.trim() === "") clipCheck.running = true
        }
    }

    Process {
        id: startSw
        command: ["sh", "-c", "command -v superwhisper >/dev/null && superwhisper start || true"]
        onStarted: saveClip.running = true
    }

    Process {
        id: vadProc
        running: true
        command: ["python3", Quickshell.env("HOME") + "/Projects/omarchy-glide/vad.py"]
        onExited: (code, st) => {
            if (!root.busy && code === 0) { stopSw.running = true; clipFallbackTimer.restart() }
        }
    }

    Process {
        id: stopSw
        command: ["sh", "-c", "command -v superwhisper >/dev/null && superwhisper stop || true"]
    }

    Process {
        id: killTts
        command: ["sh", "-c", "pkill -f speak.py 2>/dev/null; pkill -x mpv 2>/dev/null || true"]
    }

    Process {
        id: openSettings
        command: ["omarchy-glide", "settings"]
        onExited: {
            if (!root.busy) {
                hiddenInput.forceActiveFocus()
                startSw.running = true
                vadProc.running = true
            }
        }
    }

    Process {
        id: agentProc
        onExited: (code, st) => {
            hiddenInput.text = ""
            root.busy = false
            hiddenInput.forceActiveFocus()
            startSw.running = true
            vadProc.running = true
        }
    }

    PanelWindow {
        anchors { bottom: true }
        margins { bottom: 32 }
        implicitWidth: 92
        implicitHeight: 92
        color: "transparent"
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: root.busy ? WlrKeyboardFocus.None : WlrKeyboardFocus.Exclusive

        Item {
            id: logoWrap
            anchors.centerIn: parent
            width: 76
            height: 76

            // Exact official Omarchy SVG (auto-switches dark/light based on screen behind it!)
            Image {
                id: logo
                anchors.centerIn: parent
                width: 52; height: 52
                sourceSize: Qt.size(208, 208)
                source: root.lightBg ? "omarchy-black.svg" : "omarchy-white.svg"
                fillMode: Image.PreserveAspectFit
                smooth: true
                opacity: root.busy ? 0.92 : 1.0

                SequentialAnimation on scale {
                    running: !root.busy
                    loops: Animation.Infinite
                    NumberAnimation { from: 0.95; to: 1.05; duration: 1100; easing.type: Easing.InOutSine }
                    NumberAnimation { from: 1.05; to: 0.95; duration: 1100; easing.type: Easing.InOutSine }
                }
            }

            // Smooth 60 FPS "snake" frame racing around the logo while working
            Canvas {
                id: snakeCanvas
                anchors.fill: parent
                visible: root.busy
                onPaint: {
                    const ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    const pad = 5
                    const s = width - pad * 2
                    const perim = s * 4
                    const snakeLen = perim * 0.34
                    const startDist = root.snakePhase * perim

                    function pointAt(d) {
                        let t = ((d % perim) + perim) % perim
                        if (t < s) return [pad + t, pad]
                        t -= s
                        if (t < s) return [pad + s, pad + t]
                        t -= s
                        if (t < s) return [pad + s - t, pad + s]
                        t -= s
                        return [pad, pad + s - t]
                    }

                    const steps = 40
                    ctx.lineCap = "square"
                    for (let i = 0; i < steps; i++) {
                        const a = i / steps
                        const p1 = pointAt(startDist + a * snakeLen)
                        const p2 = pointAt(startDist + ((i + 1) / steps) * snakeLen)
                        ctx.strokeStyle = root.lightBg ? `rgba(9, 9, 11, ${0.15 + a * 0.85})` : `rgba(255, 255, 255, ${0.15 + a * 0.85})`
                        ctx.lineWidth = 3.2
                        ctx.beginPath()
                        ctx.moveTo(p1[0], p1[1])
                        ctx.lineTo(p2[0], p2[1])
                        ctx.stroke()
                    }
                }
            }

            TextInput {
                id: hiddenInput
                anchors.fill: parent
                opacity: 0
                focus: true
                enabled: !root.busy
                Component.onCompleted: forceActiveFocus()
                onTextChanged: {
                    if (text.trim().length > 0 && !root.busy) autoSubmit.restart()
                }
                onAccepted: {
                    autoSubmit.stop()
                    const q = text.trim()
                    if (!q || root.busy) return
                    root.busy = true
                    agentProc.command = ["omarchy-glide", "ask", q]
                    agentProc.running = true
                }
                Keys.onEscapePressed: Qt.quit()
            }

            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                onClicked: mouse => {
                    if (mouse.button === Qt.LeftButton) {
                        if (root.busy) {
                            agentProc.running = false
                            killTts.running = true
                            hiddenInput.text = ""
                            root.busy = false
                            hiddenInput.forceActiveFocus()
                            startSw.running = true
                            vadProc.running = true
                        } else {
                            stopSw.running = true
                            hiddenInput.forceActiveFocus()
                        }
                    } else if (mouse.button === Qt.MiddleButton) {
                        vadProc.running = false
                        stopSw.running = true
                        openSettings.running = true
                    } else {
                        Qt.quit()
                    }
                }
            }
        }
    }
}
