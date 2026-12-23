#!/usr/bin/env python3
"""Minimal zero-dependency Chrome DevTools Protocol (CDP) helper for Omarchy Glide."""
import base64
import hashlib
import json
import os
import socket
import struct
import sys
import urllib.parse
import urllib.request

CDP_HOST = "127.0.0.1"
CDP_PORT = int(os.environ.get("OMARCHY_GLIDE_CDP_PORT", "9222"))
STATE_FILE = "/tmp/omarchy-glide-cdp-map.json"


def _http_json(path, method="GET"):
    url = f"http://{CDP_HOST}:{CDP_PORT}{path}"
    req = urllib.request.Request(url, method=method)
    with urllib.request.urlopen(req, timeout=1.5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_page():
    tabs = _http_json("/json/list")
    pages = [t for t in tabs if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
    if not pages:
        return None
    for pg in reversed(pages):
        try:
            vis = _eval(pg["webSocketDebuggerUrl"], "document.visibilityState")
            if vis == "visible":
                return pg
        except Exception:
            pass
    return pages[-1]


def _ws_call(ws_url, method, params=None):
    parsed = urllib.parse.urlparse(ws_url)
    host = parsed.hostname or CDP_HOST
    port = parsed.port or CDP_PORT
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query

    sock = socket.create_connection((host, port), timeout=3.0)
    try:
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        sock.sendall(handshake.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(4096)
            if not chunk:
                raise RuntimeError("CDP handshake closed")
            buf += chunk
        rest = buf.split(b"\r\n\r\n", 1)[1]

        def send_text(text):
            data = text.encode("utf-8")
            header = bytearray([0x81])
            n = len(data)
            if n < 126:
                header.append(0x80 | n)
            elif n < 65536:
                header.append(0x80 | 126)
                header.extend(struct.pack("!H", n))
            else:
                header.append(0x80 | 127)
                header.extend(struct.pack("!Q", n))
            mask = os.urandom(4)
            header.extend(mask)
            masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            sock.sendall(bytes(header) + masked)

        def read_exact(n):
            nonlocal rest
            while len(rest) < n:
                chunk = sock.recv(65536)
                if not chunk:
                    raise RuntimeError("CDP socket closed")
                rest += chunk
            out, rest = rest[:n], rest[n:]
            return out

        def recv_msg():
            while True:
                b0, b1 = read_exact(2)
                opcode = b0 & 0x0F
                masked = (b1 & 0x80) != 0
                length = b1 & 0x7F
                if length == 126:
                    length = struct.unpack("!H", read_exact(2))[0]
                elif length == 127:
                    length = struct.unpack("!Q", read_exact(8))[0]
                mask = read_exact(4) if masked else None
                payload = read_exact(length)
                if mask:
                    payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
                if opcode == 0x8:
                    raise RuntimeError("CDP closed")
                if opcode in (0x1, 0x2):
                    return payload.decode("utf-8", errors="replace")

        msg_id = 1
        send_text(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
        while True:
            raw = recv_msg()
            msg = json.loads(raw)
            if msg.get("id") == msg_id:
                return msg.get("result", {})
    finally:
        sock.close()


def _eval(ws_url, expression):
    res = _ws_call(ws_url, "Runtime.evaluate", {
        "expression": expression,
        "returnByValue": True,
        "awaitPromise": False,
    })
    return res.get("result", {}).get("value")


LIST_JS = r"""
(() => {
  const sel = 'a[href], button, input, textarea, select, [role="button"], [role="link"], [role="textbox"], [contenteditable="true"]';
  const els = Array.from(document.querySelectorAll(sel));
  const out = [];
  window.__ogEls = [];
  for (const el of els) {
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) continue;
    if (r.bottom < 0 || r.right < 0 || r.top > window.innerHeight || r.left > window.innerWidth) continue;
    const style = window.getComputedStyle(el);
    if (style.visibility === 'hidden' || style.display === 'none' || Number(style.opacity) === 0) continue;
    const label = (el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.innerText || el.value || '').trim().replace(/\s+/g, ' ').slice(0, 80);
    if (!label && el.tagName !== 'INPUT' && el.tagName !== 'TEXTAREA' && !el.isContentEditable) continue;
    const idx = window.__ogEls.length;
    window.__ogEls.push(el);
    out.push({
      id: idx,
      tag: el.tagName.toLowerCase(),
      text: label,
      href: el.tagName === 'A' ? (el.getAttribute('href') || '').slice(0, 100) : '',
      x: Math.round(r.left + r.width / 2),
      y: Math.round(r.top + r.height / 2)
    });
    if (out.length >= 60) break;
  }
  return out;
})()
"""

def main():
    args = sys.argv[1:]
    if not args:
        print("Usage: cdp.py list | click <id> | type <text> | open <url>", file=sys.stderr)
        sys.exit(2)
    cmd = args[0]
    try:
        if cmd == "open" and len(args) >= 2:
            url = urllib.parse.quote(args[1], safe=":/?&=%#")
            _http_json(f"/json/new?{url}", method="PUT")
            print("OK")
            return
        page = _get_page()
        if not page:
            print("[]" if cmd == "list" else "NO_PAGE")
            return
        ws = page["webSocketDebuggerUrl"]
        if cmd == "tabs":
            tabs = _http_json("/json/list")
            pages = [{"title": x.get("title", "")[:60], "url": x.get("url", "")} for x in tabs if x.get("type") == "page"]
            print(json.dumps(pages, ensure_ascii=False))
            return
        if cmd == "url":
            print(page.get("url", ""))
            return
        if cmd == "list":
            items = _eval(ws, LIST_JS) or []
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(items, f, ensure_ascii=False)
            print(json.dumps(items, ensure_ascii=False))
        elif cmd == "click" and len(args) >= 2:
            idx = int(args[1].lstrip("#"))
            js = f"""(() => {{
              const el = (window.__ogEls || [])[{idx}];
              if (!el) return false;
              el.scrollIntoView({{block: 'center', inline: 'center'}});
              el.focus();
              el.click();
              return true;
            }})()"""
            ok = _eval(ws, js)
            print("OK" if ok else "MISS")
        elif cmd == "clear":
            focus_js = """(() => {
              let el = document.activeElement;
              const isEdit = (e) => e && (e.isContentEditable || e.tagName === 'INPUT' || e.tagName === 'TEXTAREA');
              if (!isEdit(el)) {
                el = document.querySelector('[contenteditable="true"], textarea, input[type="text"]');
                if (el) { el.focus(); el.click(); }
              }
              return isEdit(el);
            })()"""
            if not _eval(ws, focus_js):
                print("MISS")
            else:
                _ws_call(ws, "Input.dispatchKeyEvent", {"type": "keyDown", "modifiers": 2, "key": "a", "code": "KeyA", "windowsVirtualKeyCode": 65})
                _ws_call(ws, "Input.dispatchKeyEvent", {"type": "keyUp", "modifiers": 2, "key": "a", "code": "KeyA", "windowsVirtualKeyCode": 65})
                _ws_call(ws, "Input.dispatchKeyEvent", {"type": "keyDown", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
                _ws_call(ws, "Input.dispatchKeyEvent", {"type": "keyUp", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8})
                print("OK")
        elif cmd == "type" and len(args) >= 2:
            text = " ".join(args[1:])
            focus_js = """(() => {
              let el = document.activeElement;
              const isEdit = (e) => e && (e.isContentEditable || e.tagName === 'INPUT' || e.tagName === 'TEXTAREA');
              if (!isEdit(el)) {
                el = document.querySelector('[contenteditable="true"], textarea, input[type="text"]');
                if (el) { el.focus(); el.click(); }
              }
              return isEdit(el);
            })()"""
            if not _eval(ws, focus_js):
                print("MISS")
            else:
                _ws_call(ws, "Input.insertText", {"text": text})
                print("OK")
        else:
            print("ERR")
    except Exception:
        print("[]" if cmd == "list" else "NO_CDP")


if __name__ == "__main__":
    main()
