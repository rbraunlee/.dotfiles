-- Send editor context to the OpenCode TUI over its local API. OpenCode itself
-- runs in a tmux pane (config.opencode_pane); <leader>ot toggles that pane.
-- Prompts go to the most recently updated session for Neovim's directory, and
-- only when one of these mappings is used.
local function opencode() return require('opencode') end

return {
  'nickjvandyke/opencode.nvim',
  init = function()
    ---@type opencode.Opts
    vim.g.opencode_opts = {
      server = {
        start = function() require('config.opencode_pane').start() end,
      },
    }
  end,
  keys = {
    { '<leader>oa', function() opencode().ask('@this: ') end, mode = { 'n', 'x' },
      desc = '[O]penCode [A]sk about this' },
    { '<leader>os', function() opencode().select() end, mode = { 'n', 'x' },
      desc = '[O]penCode [S]elect action' },
    { 'go', function() return opencode().operator('@this') end, mode = { 'n', 'x' }, expr = true,
      desc = 'Send range to OpenCode' },
    { 'goo', function() return opencode().operator('@this') .. '_' end, expr = true,
      desc = 'Send line to OpenCode' },
  },
}
