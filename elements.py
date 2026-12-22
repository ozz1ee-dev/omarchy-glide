#!/usr/bin/env python3
"""Read visible interactive AT-SPI2 elements from the focused desktop window."""
import json

ROLES = {
    "push button", "toggle button", "check box", "radio button",
    "link", "menu item", "tab", "page tab", "text", "entry",
    "password text", "combo box", "list item", "tree item", "icon",
}

def collect(node, out, depth=0, max_items=80):
    if len(out) >= max_items or depth > 14 or node is None:
        return
    try:
        role = node.get_role_name() or ""
        name = (node.get_name() or "").strip()
        if role in ROLES and name:
            comp = node.get_component_iface()
            if comp is not None:
                from gi.repository import Atspi
                ext = comp.get_extents(Atspi.CoordType.SCREEN)
                if ext.width > 4 and ext.height > 4 and ext.x >= 0 and ext.y >= 0:
                    cx = int(ext.x + ext.width / 2)
                    cy = int(ext.y + ext.height / 2)
                    out.append({
                        "id": len(out) + 1,
                        "role": role,
                        "name": name[:60],
                        "x": cx,
                        "y": cy,
                    })
    except Exception:
        pass
    try:
        n = node.get_child_count()
        for i in range(min(n, 120)):
            if len(out) >= max_items:
                break
            collect(node.get_child_at_index(i), out, depth + 1, max_items)
    except Exception:
        pass

def get_elements(max_items=80):
    try:
        import gi
        gi.require_version("Atspi", "2.0")
        from gi.repository import Atspi
        desk = Atspi.get_desktop(0)
        out = []
        for i in range(desk.get_child_count()):
            app = desk.get_child_at_index(i)
            if not app:
                continue
            for j in range(app.get_child_count()):
                win = app.get_child_at_index(j)
                if not win:
                    continue
                try:
                    st = win.get_state_set()
                    if st and st.contains(Atspi.StateType.ACTIVE):
                        collect(win, out, 0, max_items)
                        if out:
                            return out
                except Exception:
                    continue
        return out
    except Exception:
        return []

if __name__ == "__main__":
    print(json.dumps(get_elements(), ensure_ascii=False))
