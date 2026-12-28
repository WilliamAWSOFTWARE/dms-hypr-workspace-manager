#!/usr/bin/env python3
"""
Hyprland Layout Manager backend helper.
Queries and applies layouts (global or per-workspace), scrolling/scroller support,
and big-area window rotation/promotion in Hyprland 0.50+ via hyprctl eval (Lua) and classic IPC.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

_has_lua_cached = None
_scrolling_name_cached = None

STATE_CACHE_FILE = Path(f"/run/user/{os.getuid()}/dms-hypr-workspace-layouts.json")
PLUGIN_DIR = Path(__file__).resolve().parent
BIG_AREA_LUA = PLUGIN_DIR / "assets" / "big_area.lua"

MASTER_ORIENTATIONS = {
    "tile": "left",
    "right_tile": "right",
    "vertical_tile": "top",
    "center_tile": "center",
    "vertical_fair": "bottom",
}

ORIENTATION_TO_LAYOUT = {
    "left": "tile",
    "right": "right_tile",
    "top": "vertical_tile",
    "center": "center_tile",
    "bottom": "vertical_fair",
}


def load_ws_cache():
    try:
        if STATE_CACHE_FILE.exists():
            data = json.loads(STATE_CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {"workspaces": {}}


def save_ws_cache(data):
    try:
        STATE_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE_CACHE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        tmp.replace(STATE_CACHE_FILE)
    except Exception:
        pass


def has_lua():
    global _has_lua_cached
    if _has_lua_cached is not None:
        return _has_lua_cached
    try:
        res = subprocess.run(["hyprctl", "eval", "return 1"], capture_output=True, text=True, timeout=1)
        _has_lua_cached = (res.returncode == 0 and "unknown request" not in (res.stdout or "").lower())
    except Exception:
        _has_lua_cached = False
    return _has_lua_cached


def detect_scrolling_layout_name():
    """Hyprland 0.54+ ships built-in 'scrolling'; older setups use external 'scroller' plugin."""
    global _scrolling_name_cached
    if _scrolling_name_cached is not None:
        return _scrolling_name_cached
    try:
        res = subprocess.run(["hyprctl", "-j", "getoption", "scrolling:column_width"], capture_output=True, text=True, timeout=1)
        if res.returncode == 0 and "column_width" in (res.stdout or ""):
            _scrolling_name_cached = "scrolling"
            return _scrolling_name_cached
    except Exception:
        pass
    _scrolling_name_cached = "scroller"
    return _scrolling_name_cached


def hypr_eval(code):
    try:
        res = subprocess.run(["hyprctl", "eval", code], capture_output=True, text=True, timeout=2)
        return res.returncode == 0
    except Exception as e:
        sys.stderr.write(f"hypr_eval error: {e}\n")
        return False


def hypr_dispatch(cmd):
    try:
        args = ["hyprctl", "dispatch"] + cmd.split()
        res = subprocess.run(args, capture_output=True, text=True, timeout=2)
        return res.returncode == 0
    except Exception as e:
        sys.stderr.write(f"hypr_dispatch error: {e}\n")
        return False


def hypr_keyword(key, val):
    try:
        res = subprocess.run(["hyprctl", "keyword", key, str(val)], capture_output=True, text=True, timeout=2)
        return res.returncode == 0
    except Exception as e:
        sys.stderr.write(f"hypr_keyword error: {e}\n")
        return False


def _decode_json_stream(raw_text):
    decoder = json.JSONDecoder()
    idx = 0
    items = []
    length = len(raw_text)
    while idx < length:
        while idx < length and raw_text[idx].isspace():
            idx += 1
        if idx >= length:
            break
        try:
            obj, end = decoder.raw_decode(raw_text, idx)
            items.append(obj)
            idx = end
        except Exception:
            break
    return items


def get_state(target_monitor=None):
    gl = "dwindle"
    mo = "left"
    mons = []
    aw = {}
    workspaces = []

    try:
        batch_cmd = "j/getoption general:layout ; j/getoption master:orientation ; j/monitors ; j/activewindow ; j/workspaces"
        raw = subprocess.check_output(["hyprctl", "--batch", batch_cmd], timeout=2).decode()
        items = _decode_json_stream(raw)
        if len(items) >= 1 and isinstance(items[0], dict):
            gl = items[0].get("str", "dwindle")
        if len(items) >= 2 and isinstance(items[1], dict):
            mo = items[1].get("str", "left")
        if len(items) >= 3 and isinstance(items[2], list):
            mons = items[2]
        if len(items) >= 4 and isinstance(items[3], dict):
            aw = items[3]
        if len(items) >= 5 and isinstance(items[4], list):
            workspaces = items[4]
    except Exception:
        for opt, default in (("general:layout", "dwindle"), ("master:orientation", "left")):
            try:
                val = json.loads(subprocess.check_output(["hyprctl", "-j", "getoption", opt], timeout=1)).get("str", default)
                if opt == "general:layout":
                    gl = val
                else:
                    mo = val
            except Exception:
                pass
        try:
            mons = json.loads(subprocess.check_output(["hyprctl", "-j", "monitors"], timeout=1))
        except Exception:
            pass
        try:
            aw = json.loads(subprocess.check_output(["hyprctl", "-j", "activewindow"], timeout=1))
        except Exception:
            pass
        try:
            workspaces = json.loads(subprocess.check_output(["hyprctl", "-j", "workspaces"], timeout=1))
        except Exception:
            pass

    target_ws = None
    target_mon_info = None
    if target_monitor and mons:
        for m in mons:
            if str(m.get("name", "")).strip().lower() == str(target_monitor).strip().lower():
                target_ws = m.get("activeWorkspace", {})
                target_mon_info = m
                break

    if target_ws and target_ws.get("id"):
        ws = target_ws
        ws_id = ws.get("id")
        monitor_name = target_mon_info.get("name", target_monitor) if target_mon_info else target_monitor
        if aw.get("workspace", {}).get("id") != ws_id:
            aw = {}
    else:
        ws = aw.get("workspace", {})
        monitor_name = target_monitor or ""
        if mons:
            for m in mons:
                if m.get("focused"):
                    ws = m.get("activeWorkspace", ws)
                    monitor_name = m.get("name", monitor_name)
                    break

    current_ws_id = ws.get("id")
    ws_full_info = None
    if workspaces and current_ws_id is not None:
        for w in workspaces:
            if w.get("id") == current_ws_id:
                ws_full_info = w
                break

    # Check if workspace has a per-workspace tiledLayout override
    if ws_full_info:
        ws_tiled = ws_full_info.get("tiledLayout")
        if ws_tiled and ws_tiled in ("dwindle", "master", "scroller", "scrolling"):
            gl = ws_tiled

    # Check cached per-workspace master orientation (since master:orientation option is global)
    ws_cache = load_ws_cache().get("workspaces", {})
    ws_entry = ws_cache.get(str(current_ws_id)) if current_ws_id is not None else None
    if gl == "master" and isinstance(ws_entry, dict) and ws_entry.get("orientation") in ORIENTATION_TO_LAYOUT:
        mo = ws_entry["orientation"]

    fs = bool(aw.get("fullscreen", 0))
    if not fs and ws_full_info and ws_full_info.get("hasfullscreen"):
        fs = True

    grouped = bool(aw.get("grouped", []))
    floating = bool(aw.get("floating", False))
    pinned = bool(aw.get("pinned", False))

    if fs:
        layout_id = "monocle"
    elif grouped:
        layout_id = "deck"
    elif gl in ("scroller", "scrolling"):
        layout_id = "scroller"
    elif gl == "master":
        layout_id = ORIENTATION_TO_LAYOUT.get(mo, "tile")
    elif gl == "dwindle":
        layout_id = "dwindle"
    else:
        layout_id = gl

    LAYOUT_METAS = {
        "tile": ("Tile", "T", "view_quilt"),
        "right_tile": ("Right Tile", "RT", "view_sidebar"),
        "vertical_tile": ("Vertical Tile", "VT", "clarify"),
        "center_tile": ("Center Tile", "CT", "view_compact"),
        "vertical_fair": ("Vertical Fair", "VF", "vertical_distribute"),
        "dwindle": ("Dwindle", "DW", "account_tree"),
        "monocle": ("Monocle", "M", "fullscreen"),
        "deck": ("Deck", "K", "layers"),
        "scroller": ("Scrolling", "S", "view_carousel"),
    }

    meta = LAYOUT_METAS.get(layout_id, (layout_id.capitalize(), layout_id[:2].upper(), "view_quilt"))

    return {
        "currentLayout": layout_id,
        "layoutLabel": meta[0],
        "layoutCode": meta[1],
        "layoutIcon": meta[2],
        "generalLayout": gl,
        "masterOrientation": mo,
        "isFullscreen": fs,
        "isGrouped": grouped,
        "isFloating": floating,
        "isPinned": pinned,
        "isBigAreaLayout": gl in ("master", "dwindle"),
        "hasLua": has_lua(),
        "activeWorkspace": ws.get("id", 1),
        "workspaceName": ws.get("name", "1"),
        "monitor": monitor_name,
        "activeTitle": aw.get("title", ""),
        "activeClass": aw.get("class", ""),
        "windowAddress": aw.get("address", ""),
    }


def ensure_monitor_focus(target_monitor):
    if not target_monitor:
        return
    try:
        mons = json.loads(subprocess.check_output(["hyprctl", "-j", "monitors"], timeout=1))
        for m in mons:
            if str(m.get("name", "")).strip().lower() == str(target_monitor).strip().lower():
                ws_id = m.get("activeWorkspace", {}).get("id")
                mon_name = m.get("name")
                if has_lua():
                    if ws_id is not None:
                        hypr_eval(f"pcall(function() hl.dispatch(hl.dsp.focus({{ workspace = {ws_id} }})) end)")
                    if mon_name:
                        hypr_eval(f"pcall(function() hl.dispatch(hl.dsp.focus({{ monitor = '{mon_name}' }})) end)")
                else:
                    if mon_name:
                        hypr_dispatch(f"focusmonitor {mon_name}")
                    if ws_id is not None:
                        hypr_dispatch(f"workspace {ws_id}")
                break
    except Exception:
        pass


def _apply_workspace_layout(ws_id, layout_id, use_lua):
    """Apply layout to a single workspace via workspace_rule + per-workspace orientation."""
    ws_str = str(ws_id)
    if layout_id in MASTER_ORIENTATIONS:
        ori = MASTER_ORIENTATIONS[layout_id]
        if use_lua:
            hypr_eval(f"hl.workspace_rule({{ workspace = '{ws_str}', layout = 'master' }})")
            hypr_eval(f"pcall(function() hl.dispatch(hl.dsp.layout('orientation{ori}')) end)")
        else:
            hypr_keyword("workspace", f"{ws_str},layout:master")
            hypr_dispatch(f"layoutmsg orientation{ori}")
        cache = load_ws_cache()
        cache.setdefault("workspaces", {})[ws_str] = {"layout": "master", "orientation": ori, "layout_id": layout_id}
        save_ws_cache(cache)
    elif layout_id in ("scroller", "scrolling"):
        sc_name = detect_scrolling_layout_name()
        if use_lua:
            hypr_eval(f"pcall(function() hl.workspace_rule({{ workspace = '{ws_str}', layout = '{sc_name}' }}) end)")
        else:
            hypr_keyword("workspace", f"{ws_str},layout:{sc_name}")
        cache = load_ws_cache()
        cache.setdefault("workspaces", {})[ws_str] = {"layout": sc_name, "layout_id": "scroller"}
        save_ws_cache(cache)
    else:
        target = "dwindle" if layout_id == "dwindle" else layout_id
        if use_lua:
            hypr_eval(f"hl.workspace_rule({{ workspace = '{ws_str}', layout = '{target}' }})")
        else:
            hypr_keyword("workspace", f"{ws_str},layout:{target}")
        cache = load_ws_cache()
        cache.setdefault("workspaces", {})[ws_str] = {"layout": target, "layout_id": layout_id}
        save_ws_cache(cache)


def _apply_global_layout(layout_id, use_lua):
    """Apply layout globally across all workspaces."""
    cache = load_ws_cache()
    if cache.get("workspaces"):
        cache["workspaces"] = {}
        save_ws_cache(cache)

    if use_lua:
        if layout_id == "dwindle":
            hypr_eval("hl.config({ general = { layout = 'dwindle' } })")
        elif layout_id in MASTER_ORIENTATIONS:
            ori = MASTER_ORIENTATIONS[layout_id]
            hypr_eval(f"hl.config({{ general = {{ layout = 'master' }}, master = {{ orientation = '{ori}' }} }})")
        elif layout_id in ("scroller", "scrolling"):
            sc_name = detect_scrolling_layout_name()
            hypr_eval(f"pcall(function() hl.config({{ general = {{ layout = '{sc_name}' }} }}) end)")
        else:
            hypr_eval(f"hl.config({{ general = {{ layout = '{layout_id}' }} }})")
    else:
        if layout_id == "dwindle":
            hypr_keyword("general:layout", "dwindle")
        elif layout_id in MASTER_ORIENTATIONS:
            ori = MASTER_ORIENTATIONS[layout_id]
            hypr_keyword("general:layout", "master")
            hypr_keyword("master:orientation", ori)
        elif layout_id in ("scroller", "scrolling"):
            sc_name = detect_scrolling_layout_name()
            hypr_keyword("general:layout", sc_name)
        else:
            hypr_keyword("general:layout", layout_id)


def set_layout(layout_id, target_monitor=None, scope="workspace"):
    if target_monitor:
        ensure_monitor_focus(target_monitor)

    current = get_state(target_monitor)
    is_fs = current.get("isFullscreen", False)
    is_grp = current.get("isGrouped", False)
    ws_id = current.get("activeWorkspace", 1)
    use_lua = has_lua()

    if layout_id == "monocle":
        if use_lua:
            hypr_eval("hl.dispatch(hl.dsp.window.fullscreen())")
        else:
            hypr_dispatch("fullscreen 1")
    elif layout_id == "deck":
        if is_fs:
            if use_lua:
                hypr_eval("hl.dispatch(hl.dsp.window.fullscreen())")
            else:
                hypr_dispatch("fullscreen 1")
        if not is_grp:
            if use_lua:
                hypr_eval("hl.dispatch(hl.dsp.group.toggle())")
            else:
                hypr_dispatch("togglegroup")
    else:
        if is_fs:
            if use_lua:
                hypr_eval("hl.dispatch(hl.dsp.window.fullscreen())")
            else:
                hypr_dispatch("fullscreen 1")

        if scope == "workspace" and ws_id is not None:
            _apply_workspace_layout(ws_id, layout_id, use_lua)
        else:
            _apply_global_layout(layout_id, use_lua)

    return get_state(target_monitor)


def restore_workspace_layouts():
    """Re-apply cached per-workspace layout rules after hyprctl reload."""
    cache = load_ws_cache()
    ws_map = cache.get("workspaces", {})
    if not ws_map:
        return {"restored": 0}
    use_lua = has_lua()
    count = 0
    for ws_str, info in ws_map.items():
        layout = info.get("layout")
        if not layout:
            continue
        if use_lua:
            hypr_eval(f"pcall(function() hl.workspace_rule({{ workspace = '{ws_str}', layout = '{layout}' }}) end)")
        else:
            hypr_keyword("workspace", f"{ws_str},layout:{layout}")
        count += 1
    return {"restored": count}


def _dwindle_promote_lua():
    return (
        "local w = hl.get_active_window(); "
        "if not w or w.floating then return end; "
        "local ws = hl.get_active_workspace(); "
        "local l = ws and ws.tiled_layout or nil; "
        "if l == 'master' then "
        "  hl.dispatch(hl.dsp.layout('swapwithmaster master ignoremaster')); "
        "elseif l == 'dwindle' then "
        "  hl.dispatch(hl.dsp.layout('movetoroot')); "
        "  local cur = hl.get_active_window(); "
        "  if cur and not cur.floating and cur.workspace and cur.at then "
        "    for _, o in ipairs(hl.get_workspace_windows(cur.workspace.id) or {}) do "
        "      if o and not o.floating and o.at and (o.at.x < cur.at.x or o.at.y < cur.at.y) then "
        "        hl.dispatch(hl.dsp.layout('swapsplit')); "
        "        break; "
        "      end "
        "    end "
        "  end "
        "end"
    )


def _roll_lua(next_win=True):
    nxt = "true" if next_win else "false"
    msg = "rollnext" if next_win else "rollprev"
    return (
        "local ws = hl.get_active_workspace(); "
        "local l = ws and ws.tiled_layout or nil; "
        f"if l == 'master' then hl.dispatch(hl.dsp.layout('{msg}')); "
        f"elseif l == 'dwindle' then hl.dispatch(hl.dsp.window.cycle_next({{ next = {nxt} }})); "
        + _dwindle_promote_lua()
        + " end"
    )


def quick_action(action, target_monitor=None):
    if target_monitor:
        ensure_monitor_focus(target_monitor)

    use_lua = has_lua()
    if action == "toggle_floating":
        if use_lua:
            hypr_eval("hl.dispatch(hl.dsp.window.float({ action = 'toggle' }))")
        else:
            hypr_dispatch("togglefloating")
    elif action == "toggle_fullscreen":
        if use_lua:
            hypr_eval("hl.dispatch(hl.dsp.window.fullscreen())")
        else:
            hypr_dispatch("fullscreen")
    elif action == "toggle_pin":
        if use_lua:
            hypr_eval("hl.dispatch(hl.dsp.window.pin())")
        else:
            hypr_dispatch("pin")
    elif action == "toggle_group":
        if use_lua:
            hypr_eval("hl.dispatch(hl.dsp.group.toggle())")
        else:
            hypr_dispatch("togglegroup")
    elif action == "toggle_split":
        if use_lua:
            hypr_eval("hl.dispatch(hl.dsp.layout('togglesplit'))")
        else:
            hypr_dispatch("layoutmsg togglesplit")
    elif action in ("swap_master", "promote"):
        if use_lua:
            hypr_eval(f"pcall(function() {_dwindle_promote_lua()} end)")
        else:
            st = get_state(target_monitor)
            if st.get("generalLayout") == "master":
                hypr_dispatch("layoutmsg swapwithmaster master ignoremaster")
            elif st.get("generalLayout") == "dwindle":
                hypr_dispatch("layoutmsg movetoroot")
    elif action in ("roll_next", "roll_prev"):
        is_next = (action == "roll_next")
        if use_lua:
            hypr_eval(f"pcall(function() {_roll_lua(is_next)} end)")
        else:
            st = get_state(target_monitor)
            if st.get("generalLayout") == "master":
                hypr_dispatch("layoutmsg rollnext" if is_next else "layoutmsg rollprev")
            elif st.get("generalLayout") == "dwindle":
                hypr_dispatch("cyclenext" if is_next else "cyclenext prev")
                hypr_dispatch("layoutmsg movetoroot")

    return get_state(target_monitor)


def configure_big_area(swipe=False, click_promote=False, alt_tab=False, swipe_step=100):
    """Apply or tear down the opt-in Hyprland Lua big-area helper module."""
    if not has_lua():
        return {"ok": False, "reason": "Hyprland Lua runtime not available"}
    if not BIG_AREA_LUA.exists():
        return {"ok": False, "reason": f"Missing {BIG_AREA_LUA}"}

    lua_path = str(BIG_AREA_LUA).replace("\\", "\\\\").replace("'", "\\'")
    if not (swipe or click_promote or alt_tab):
        code = "if _G.__dms_hypr_big_area and _G.__dms_hypr_big_area.teardown then _G.__dms_hypr_big_area.teardown() end"
        ok = hypr_eval(code)
        return {"ok": ok, "enabled": False}

    step = max(30, min(400, int(swipe_step)))
    s_b = "true" if swipe else "false"
    c_b = "true" if click_promote else "false"
    a_b = "true" if alt_tab else "false"
    code = (
        f"local m = _G.__dms_hypr_big_area or dofile('{lua_path}'); "
        f"m.setup({{ swipe = {s_b}, swipe_fingers = 3, swipe_step = {step}, "
        f"click_to_promote = {c_b}, alt_tab_roll = {a_b} }})"
    )
    ok = hypr_eval(code)
    return {"ok": ok, "enabled": True, "swipe": swipe, "click_to_promote": click_promote, "alt_tab_roll": alt_tab}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "get"
    if cmd == "get":
        target_mon = sys.argv[2] if len(sys.argv) >= 3 and sys.argv[2] else None
        print(json.dumps(get_state(target_mon)))
    elif cmd == "set" and len(sys.argv) >= 3:
        layout_id = sys.argv[2]
        target_mon = sys.argv[3] if len(sys.argv) >= 4 and sys.argv[3] else None
        scope = sys.argv[4] if len(sys.argv) >= 5 and sys.argv[4] else "workspace"
        print(json.dumps(set_layout(layout_id, target_mon, scope)))
    elif cmd == "action" and len(sys.argv) >= 3:
        action = sys.argv[2]
        target_mon = sys.argv[3] if len(sys.argv) >= 4 and sys.argv[3] else None
        print(json.dumps(quick_action(action, target_mon)))
    elif cmd == "restore":
        print(json.dumps(restore_workspace_layouts()))
    elif cmd == "big-area":
        swipe = len(sys.argv) >= 3 and sys.argv[2].lower() in ("1", "true", "on", "yes")
        click = len(sys.argv) >= 4 and sys.argv[3].lower() in ("1", "true", "on", "yes")
        alttab = len(sys.argv) >= 5 and sys.argv[4].lower() in ("1", "true", "on", "yes")
        step = int(sys.argv[5]) if len(sys.argv) >= 6 else 100
        print(json.dumps(configure_big_area(swipe, click, alttab, step)))
    else:
        print(json.dumps(get_state()))


if __name__ == "__main__":
    main()
