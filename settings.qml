import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root
    property string cfgBackend: "codex"
    property string cfgModel: "default"
    property string cfgTts: "auto"
    property int cfgTtl: 8
    readonly property bool isPl: ((Quickshell.env("LANG") || Qt.locale().name || "").toLowerCase().startsWith("pl"))
    property string saveMsg: ""

    property var modelsByBackend: ({
        "codex": ["default"],
        "opencode": ["opencode-go/deepseek-v4.1-flash"],
        "agy": ["default"],
        "openai": ["google/gemini-2.5-flash"]
    })

    FileView {
        id: cfgFile
        path: Quickshell.env("HOME") + "/.config/omarchy-glide/config.json"
        onLoaded: {
            try {
                const d = JSON.parse(text())
                root.cfgBackend = d.backend || "codex"
                root.cfgModel = (root.cfgBackend === "codex" ? d.codex_model : (root.cfgBackend === "opencode" ? d.opencode_model : d.model)) || "default"
                root.cfgTts = d.tts_voice || "auto"
                root.cfgTtl = Number(d.overlay_ttl_seconds || 8)
            } catch (e) {}
        }
    }

    Process {
        id: modelsProc
        running: true
        command: ["python3", Quickshell.env("HOME") + "/Projects/omarchy-glide/list_models.py"]
        stdout: StdioCollector {
            onStreamFinished: {
                try { root.modelsByBackend = JSON.parse(text) } catch (e) {}
            }
        }
    }

    Process {
        id: saveProc
        onExited: (code, st) => {
            root.saveMsg = code === 0 ? (root.isPl ? "Zapisano" : "Saved") : (root.isPl ? "Błąd" : "Error")
            if (code === 0) closeTimer.start()
        }
    }

    Timer { id: closeTimer; interval: 600; onTriggered: Qt.quit() }

    PanelWindow {
        anchors { top: true; bottom: true; left: true; right: true }
        color: "#99000000"
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive

        Shortcut { sequence: "Escape"; onActivated: Qt.quit() }
        MouseArea { anchors.fill: parent; onClicked: Qt.quit() }

        Rectangle {
            anchors.centerIn: parent
            width: 560
            height: mainCol.implicitHeight + 48
            radius: 18
            color: "#09090b"
            border.color: "#27272a"
            border.width: 1
            clip: true

            MouseArea { anchors.fill: parent }

            ColumnLayout {
                id: mainCol
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 24
                spacing: 18

                // Header (crisp 22x22 logo using Layout.preferredWidth/Height!)
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Image {
                        Layout.preferredWidth: 22
                        Layout.preferredHeight: 22
                        source: "omarchy-white.svg"
                        fillMode: Image.PreserveAspectFit
                        smooth: true
                    }
                    Text { text: "Omarchy Glide"; color: "#ffffff"; font.pixelSize: 16; font.bold: true }
                    Text { text: root.isPl ? "Ustawienia" : "Settings"; color: "#71717a"; font.pixelSize: 13 }
                    Item { Layout.fillWidth: true }
                    Rectangle {
                        Layout.preferredWidth: 28
                        Layout.preferredHeight: 28
                        radius: 14
                        color: xHover.containsMouse ? "#27272a" : "transparent"
                        Text { anchors.centerIn: parent; text: "×"; color: "#e4e4e7"; font.pixelSize: 18 }
                        MouseArea { id: xHover; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Qt.quit() }
                    }
                }

                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: "#27272a" }

                // Agent CLI
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 8
                    Text { text: "AGENT CLI"; color: "#71717a"; font.pixelSize: 10; font.letterSpacing: 1.2; font.bold: true }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Repeater {
                            model: Object.keys(root.modelsByBackend)
                            Rectangle {
                                required property string modelData
                                Layout.fillWidth: true
                                Layout.preferredHeight: 34
                                radius: 9
                                color: root.cfgBackend === modelData ? "#ffffff" : "#18181b"
                                border.color: root.cfgBackend === modelData ? "#ffffff" : "#27272a"
                                Text {
                                    anchors.centerIn: parent
                                    text: modelData === "claude" ? "Claude Code" : (modelData === "codex" ? "Codex" : (modelData === "opencode" ? "OpenCode" : "Antigravity"))
                                    color: root.cfgBackend === modelData ? "#09090b" : "#e4e4e7"
                                    font.pixelSize: 12; font.bold: root.cfgBackend === modelData
                                }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.cfgBackend = modelData }
                            }
                        }
                    }
                }

                // Live models dropdown (full list from selected CLI agent)
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 8
                    Text { text: "MODEL"; color: "#71717a"; font.pixelSize: 10; font.letterSpacing: 1.2; font.bold: true }
                    ComboBox {
                        id: modelCombo
                        Layout.fillWidth: true
                        Layout.preferredHeight: 36
                        model: root.modelsByBackend[root.cfgBackend] || ["default"]
                        currentIndex: Math.max(0, model.indexOf(root.cfgModel))
                        onActivated: idx => root.cfgModel = model[idx]
                        background: Rectangle {
                            color: "#18181b"
                            radius: 9
                            border.color: "#27272a"
                            border.width: 1
                        }
                        contentItem: Text {
                            leftPadding: 12
                            rightPadding: 28
                            text: modelCombo.displayText
                            color: "#ffffff"
                            font.pixelSize: 12
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }
                        popup: Popup {
                            y: modelCombo.height + 4
                            width: modelCombo.width
                            implicitHeight: Math.min(260, contentItem.implicitHeight)
                            padding: 4
                            background: Rectangle { color: "#121215"; radius: 10; border.color: "#27272a"; border.width: 1 }
                            contentItem: ListView {
                                clip: true
                                implicitHeight: contentHeight
                                model: modelCombo.popup.visible ? modelCombo.delegateModel : null
                                currentIndex: modelCombo.highlightedIndex
                                ScrollIndicator.vertical: ScrollIndicator {}
                            }
                        }
                        delegate: ItemDelegate {
                            width: modelCombo.width - 8
                            height: 30
                            highlighted: modelCombo.highlightedIndex === index
                            contentItem: Text {
                                text: modelData
                                color: highlighted ? "#09090b" : "#e4e4e7"
                                font.pixelSize: 12
                                verticalAlignment: Text.AlignVCenter
                                elide: Text.ElideRight
                            }
                            background: Rectangle {
                                radius: 6
                                color: highlighted ? "#ffffff" : "transparent"
                            }
                        }
                    }
                }

                // TTS Voice dropdown (multi-language edge-tts neural voices)
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 8
                    Text { text: root.isPl ? "GŁOS (TTS)" : "VOICE (TTS)"; color: "#71717a"; font.pixelSize: 10; font.letterSpacing: 1.2; font.bold: true }
                    ComboBox {
                        id: ttsCombo
                        Layout.fillWidth: true
                        Layout.preferredHeight: 36
                        property var voices: [
                            { id: "auto", label: "Auto (PL / EN)" },
                            { id: "off", label: root.isPl ? "Wyłączony (Off)" : "Off" },
                            { id: "pl-PL-ZofiaNeural", label: "Polski — Zofia" },
                            { id: "pl-PL-MarekNeural", label: "Polski — Marek" },
                            { id: "en-GB-SoniaNeural", label: "English (UK) — Sonia" },
                            { id: "en-GB-RyanNeural", label: "English (UK) — Ryan" },
                            { id: "en-US-AriaNeural", label: "English (US) — Aria" },
                            { id: "en-US-GuyNeural", label: "English (US) — Guy" },
                            { id: "de-DE-KatjaNeural", label: "Deutsch — Katja" },
                            { id: "de-DE-ConradNeural", label: "Deutsch — Conrad" },
                            { id: "fr-FR-DeniseNeural", label: "Français — Denise" },
                            { id: "fr-FR-HenriNeural", label: "Français — Henri" },
                            { id: "es-ES-ElviraNeural", label: "Español — Elvira" },
                            { id: "es-ES-AlvaroNeural", label: "Español — Alvaro" },
                            { id: "it-IT-ElsaNeural", label: "Italiano — Elsa" },
                            { id: "pt-PT-RaquelNeural", label: "Português — Raquel" },
                            { id: "nl-NL-ColetteNeural", label: "Nederlands — Colette" },
                            { id: "uk-UA-PolinaNeural", label: "Українська — Polina" },
                            { id: "cs-CZ-VlastaNeural", label: "Čeština — Vlasta" },
                            { id: "ja-JP-NanamiNeural", label: "日本語 — Nanami" }
                        ]
                        model: voices.map(v => v.label)
                        currentIndex: {
                            const i = voices.findIndex(v => v.id === root.cfgTts)
                            return i >= 0 ? i : 0
                        }
                        onActivated: idx => root.cfgTts = voices[idx].id
                        background: Rectangle { color: "#18181b"; radius: 9; border.color: "#27272a"; border.width: 1 }
                        contentItem: Text {
                            leftPadding: 12; rightPadding: 28
                            text: ttsCombo.displayText
                            color: "#ffffff"; font.pixelSize: 12
                            verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
                        }
                        popup: Popup {
                            y: ttsCombo.height + 4; width: ttsCombo.width
                            implicitHeight: Math.min(240, contentItem.implicitHeight)
                            padding: 4
                            background: Rectangle { color: "#121215"; radius: 10; border.color: "#27272a"; border.width: 1 }
                            contentItem: ListView {
                                clip: true; implicitHeight: contentHeight
                                model: ttsCombo.popup.visible ? ttsCombo.delegateModel : null
                                currentIndex: ttsCombo.highlightedIndex
                                ScrollIndicator.vertical: ScrollIndicator {}
                            }
                        }
                        delegate: ItemDelegate {
                            width: ttsCombo.width - 8; height: 30
                            highlighted: ttsCombo.highlightedIndex === index
                            contentItem: Text {
                                text: modelData
                                color: highlighted ? "#09090b" : "#e4e4e7"
                                font.pixelSize: 12; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
                            }
                            background: Rectangle { radius: 6; color: highlighted ? "#ffffff" : "transparent" }
                        }
                    }
                }

                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: "#27272a" }

                // Footer row: TTL + Save
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    Text { text: root.isPl ? "CZAS ANIMACJI" : "ANIMATION TTL"; color: "#71717a"; font.pixelSize: 10; font.letterSpacing: 1.2; font.bold: true }
                    Repeater {
                        model: [5, 8, 15]
                        Rectangle {
                            required property int modelData
                            Layout.preferredWidth: 46
                            Layout.preferredHeight: 30
                            radius: 8
                            color: root.cfgTtl === modelData ? "#ffffff" : "#18181b"
                            border.color: root.cfgTtl === modelData ? "#ffffff" : "#27272a"
                            Text { anchors.centerIn: parent; text: modelData + "s"; color: root.cfgTtl === modelData ? "#09090b" : "#d4d4d8"; font.pixelSize: 11; font.bold: root.cfgTtl === modelData }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.cfgTtl = modelData }
                        }
                    }
                    Item { Layout.fillWidth: true }
                    Text { text: root.saveMsg; color: "#ffffff"; font.pixelSize: 12 }
                    Rectangle {
                        Layout.preferredWidth: 104
                        Layout.preferredHeight: 34
                        radius: 9
                        color: "#ffffff"
                        Text { anchors.centerIn: parent; text: root.isPl ? "Zapisz" : "Save"; color: "#09090b"; font.bold: true; font.pixelSize: 12 }
                        MouseArea {
                            anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                const cmd = "import json,os,sys; p=os.path.expanduser(\"~/.config/omarchy-glide/config.json\"); d=json.load(open(p)) if os.path.exists(p) else {}; d[\"backend\"]=sys.argv[1]; d[\"tts_voice\"]=sys.argv[3]; d[\"overlay_ttl_seconds\"]=int(sys.argv[4]); k=\"codex_model\" if sys.argv[1]==\"codex\" else (\"opencode_model\" if sys.argv[1]==\"opencode\" else \"model\"); d[k]=sys.argv[2]; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,\"w\").write(json.dumps(d,indent=2))"
                                saveProc.command = ["python3", "-c", cmd, root.cfgBackend, root.cfgModel, root.cfgTts, String(root.cfgTtl)]
                                saveProc.running = true
                            }
                        }
                    }
                }
            }
        }
    }
}
