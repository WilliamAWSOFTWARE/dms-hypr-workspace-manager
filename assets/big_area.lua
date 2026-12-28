-- big_area.lua — Opt-in Hyprland Lua (0.57+) helper for dms-hypr-workspace-manager
-- Inspired by @nzx-87 (issue #1):
--   1. Rotate windows through the big area in master and dwindle layouts
--      (via 3-finger sideways swipe and/or Alt+Tab).
--   2. Promote a small tiled window to the big area on click (without hover
--      ping-pong under input:follow_mouse = 1) or via keyboard focus helpers.
--
-- Usage in ~/.config/hypr/hyprland.lua (optional — also auto-applied by the plugin
-- when enabled in Hyprland Layout Manager settings):
--   local big_area = dofile(os.getenv("HOME") .. "/.config/dms/plugins/hyprWorkspaceManager/assets/big_area.lua")
--   big_area.setup({
--       swipe = true,
--       swipe_fingers = 3,
--       swipe_step = 100,
--       click_to_promote = true,
--       alt_tab_roll = false,
--   })

local M = {}

local active_binds = {}
local active_state = {
    swipe = false,
    swipe_fingers = 3,
    swipe_step = 100,
    click_to_promote = false,
    alt_tab_roll = false,
    gesture_registered = false,
}

local function active_layout()
    local ws = hl.get_active_workspace()
    return ws and ws.tiled_layout or nil
end

local function is_big_area_layout(l)
    return l == "master" or l == "dwindle"
end

local function dwindle_big_to_corner()
    local cur = hl.get_active_window()
    if not cur or cur.floating or not cur.workspace or not cur.at then
        return
    end
    local wins = hl.get_workspace_windows(cur.workspace.id) or {}
    for _, w in ipairs(wins) do
        if w and not w.floating and w.at then
            if w.at.x < cur.at.x or w.at.y < cur.at.y then
                hl.dispatch(hl.dsp.layout("swapsplit"))
                return
            end
        end
    end
end

function M.promote()
    local w = hl.get_active_window()
    if not w or w.floating then
        return
    end
    local l = active_layout()
    if l == "master" then
        hl.dispatch(hl.dsp.layout("swapwithmaster master ignoremaster"))
    elseif l == "dwindle" then
        hl.dispatch(hl.dsp.layout("movetoroot"))
        dwindle_big_to_corner()
    end
end

function M.roll(next_win)
    local l = active_layout()
    if l == "master" then
        hl.dispatch(hl.dsp.layout(next_win and "rollnext" or "rollprev"))
    elseif l == "dwindle" then
        hl.dispatch(hl.dsp.window.cycle_next({ next = next_win and true or false }))
        M.promote()
    end
end

function M.focus_and_promote(direction)
    hl.dispatch(hl.dsp.focus({ direction = direction }))
    M.promote()
end

local function cursor_inside_window(pos, w)
    if not pos or not w or not w.at or not w.size then
        return false
    end
    return pos.x >= w.at.x
        and pos.x <= (w.at.x + w.size.x)
        and pos.y >= w.at.y
        and pos.y <= (w.at.y + w.size.y)
end

function M.teardown()
    for i = #active_binds, 1, -1 do
        local b = active_binds[i]
        if b and b.unbind then
            pcall(function() b:unbind() end)
        end
        active_binds[i] = nil
    end
    active_state.swipe = false
    active_state.click_to_promote = false
    active_state.alt_tab_roll = false
end

function M.setup(opts)
    opts = opts or {}
    M.teardown()

    active_state.swipe = opts.swipe == true
    active_state.swipe_fingers = tonumber(opts.swipe_fingers) or 3
    active_state.swipe_step = math.max(30, tonumber(opts.swipe_step) or 100)
    active_state.click_to_promote = opts.click_to_promote == true
    active_state.alt_tab_roll = opts.alt_tab_roll == true

    -- 1. Click-to-promote (non-consuming mouse:272, 1ms timer, skips bar/desktop clicks)
    if active_state.click_to_promote then
        local ok, b = pcall(function()
            return hl.bind("mouse:272", function()
                hl.timer(function()
                    if not active_state.click_to_promote then return end
                    local l = active_layout()
                    if not is_big_area_layout(l) then return end
                    local w = hl.get_active_window()
                    if not w or w.floating then return end
                    local pos = hl.get_cursor_pos()
                    if cursor_inside_window(pos, w) then
                        M.promote()
                    end
                end, { interval = 1, oneshot = true })
            end, { non_consuming = true })
        end)
        if ok and b then
            table.insert(active_binds, b)
        end
    end

    -- 2. Optional Alt+Tab / Alt+Shift+Tab rotation in master/dwindle
    if active_state.alt_tab_roll then
        local ok1, b1 = pcall(function()
            return hl.bind("ALT + Tab", function()
                local l = active_layout()
                if is_big_area_layout(l) then
                    M.roll(true)
                else
                    hl.dispatch(hl.dsp.window.cycle_next({ next = true }))
                end
            end)
        end)
        if ok1 and b1 then table.insert(active_binds, b1) end

        local ok2, b2 = pcall(function()
            return hl.bind("ALT + SHIFT + Tab", function()
                local l = active_layout()
                if is_big_area_layout(l) then
                    M.roll(false)
                else
                    hl.dispatch(hl.dsp.window.cycle_next({ next = false }))
                end
            end)
        end)
        if ok2 and b2 then table.insert(active_binds, b2) end
    end

    -- 3. 3-finger sideways swipe to rotate windows through the big area
    if active_state.swipe and not active_state.gesture_registered then
        local travel_x = 0
        local last_step = 0
        local ok_g = pcall(function()
            hl.gesture({
                fingers = active_state.swipe_fingers,
                direction = "swipe",
                action = {
                    start = function()
                        travel_x = 0
                        last_step = 0
                    end,
                    update = function(ev)
                        if not active_state.swipe then return end
                        local l = active_layout()
                        if not is_big_area_layout(l) then return end
                        local dx = (type(ev) == "table") and (ev.delta_x or ev.dx or ev.x or 0) or 0
                        travel_x = travel_x + dx
                        local step_size = active_state.swipe_step
                        local step = (travel_x >= 0)
                            and math.floor(travel_x / step_size)
                            or math.ceil(travel_x / step_size)
                        while step < last_step do
                            -- Swiped left -> next window into big slot
                            M.roll(true)
                            last_step = last_step - 1
                        end
                        while step > last_step do
                            -- Swiped right -> previous window into big slot
                            M.roll(false)
                            last_step = last_step + 1
                        end
                    end,
                    finish = function()
                        travel_x = 0
                        last_step = 0
                    end,
                },
            })
        end)
        if ok_g then
            active_state.gesture_registered = true
        end
    end
end

_G.__dms_hypr_big_area = M
return M
