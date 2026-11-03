-- One OpenCode TUI per editor instance, in a tmux pane beside Neovim's pane.
-- A real pane renders at native speed and lets vim-tmux-navigator's Ctrl+h/j/k/l
-- move between Neovim and OpenCode. Hidden panes move to a background tmux
-- window, so the conversation keeps running. Outside tmux, the Neovim terminal
-- in config.opencode_terminal is used instead.
local M = {}
local pane

local function tmux(...)
  local result = vim.system({ 'tmux', ... }, { text = true }):wait()
  if result.code ~= 0 then return nil, vim.trim(result.stderr or '') end
  return vim.trim(result.stdout)
end

local function editor_pane() return vim.env.TMUX_PANE end

-- Window that holds the pane, or nil once OpenCode has exited and closed it.
-- (display-message -t on a missing pane succeeds with empty output, so search.)
local function window_of(id)
  if not id then return nil end
  for line in vim.gsplit(tmux('list-panes', '-a', '-F', '#{pane_id} #{window_id}') or '', '\n') do
    local found, window = line:match('^(%S+) (%S+)$')
    if found == id then return window end
  end
end

local function visible()
  local window = window_of(pane)
  return window ~= nil and window == window_of(editor_pane())
end

local function fail(message)
  vim.notify('OpenCode pane: ' .. message, vim.log.levels.ERROR)
end

local function open(focus)
  if vim.fn.executable('opencode') ~= 1 then
    return fail('install opencode and ensure it is on PATH')
  end
  local args = { 'split-window', '-h', '-P', '-F', '#{pane_id}', '-t', editor_pane(),
    '-c', vim.fn.getcwd(0, 0), 'opencode' }
  if not focus then table.insert(args, 2, '-d') end
  local id, err = tmux(unpack(args))
  if not id then return fail('launch failed (' .. err .. ')') end
  pane = id
end

local function show(focus)
  local args = { 'join-pane', '-h', '-s', pane, '-t', editor_pane() }
  if not focus then table.insert(args, 2, '-d') end
  local ok, err = tmux(unpack(args))
  if not ok then fail('could not show the pane (' .. err .. ')') end
end

local function hide()
  local ok, err = tmux('break-pane', '-d', '-s', pane, '-n', 'opencode')
  if not ok then fail('could not hide the pane (' .. err .. ')') end
end

function M.in_tmux() return vim.env.TMUX ~= nil and editor_pane() ~= nil end

-- Open, hide or restore the pane; opening and restoring focus OpenCode.
function M.toggle()
  if not M.in_tmux() then return require('config.opencode_terminal').toggle() end
  if not window_of(pane) then return open(true) end
  if visible() then hide() else show(true) end
end

-- Make OpenCode visible for opencode.nvim without taking focus from Neovim.
function M.start()
  if not M.in_tmux() then
    local terminal = require('config.opencode_terminal')
    if not terminal.visible() then terminal.toggle() end
    return
  end
  if not window_of(pane) then return open(false) end
  if not visible() then show(false) end
end

return M
