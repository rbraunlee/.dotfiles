"""Drive the OpenCode tmux pane toggle against a private tmux server and a fake executable."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


CONFIG = Path(__file__).resolve().parents[3] / "common/nvim/.config/nvim"
KEYMAPS = CONFIG / "lua/config/keymaps.lua"
PLUGIN = CONFIG / "lua/plugins/opencode.lua"


@unittest.skipUnless(shutil.which("tmux"), "tmux is required for the OpenCode pane checks")
class OpenCodePane(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="nvim-opencode-pane-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.project = self.root / "project with spaces"
        self.project.mkdir()
        self.other = self.root / "other"
        self.other.mkdir()
        self.launches = self.root / "launches"
        fake = self.bin / "opencode"
        fake.write_text("#!/bin/sh\npwd >> \"$FAKE_LAUNCHES\"\nexec sleep 600\n")
        fake.chmod(0o755)
        self.path = os.pathsep.join([str(self.bin), str(Path(shutil.which("tmux")).parent), os.defpath])
        self.env = {"PATH": self.path, "SHELL": "/bin/sh", "FAKE_LAUNCHES": str(self.launches)}
        for name in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME"):
            location = self.root / name
            location.mkdir()
            self.env[name] = str(location)
        self.socket = self.root / "socket"
        self.tmux("-f", "/dev/null", "new-session", "-d", "-s", "test", "-x", "200", "-y", "50",
                  "-c", str(self.project), "sleep 600")
        self.addCleanup(lambda: subprocess.run(["tmux", "-S", str(self.socket), "kill-server"],
                                               env=self.env, capture_output=True))
        self.editor_pane = self.tmux("display-message", "-p", "-t", "test", "#{pane_id}")
        self.editor_window = self.tmux("display-message", "-p", "-t", "test", "#{window_id}")
        server_pid = self.tmux("display-message", "-p", "#{pid}")
        self.editor_env = dict(self.env, TMUX=f"{self.socket},{server_pid},0", TMUX_PANE=self.editor_pane,
                               NVIM_LOG_FILE=str(self.root / "nvim.log"))

    def tmux(self, *args):
        result = subprocess.run(["tmux", "-S", str(self.socket), *args], env=self.env,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def run_nvim(self, checks, env=None):
        script = self.root / "checks.lua"
        script.write_text("""
vim.g.mapleader = ' '
vim.opt.runtimepath:prepend(""" + repr(str(CONFIG)) + """)
dofile(""" + repr(str(KEYMAPS)) + """)
local notices = {}
vim.notify = function(msg, level) table.insert(notices, {msg = msg, level = level}) end
local pane = require('config.opencode_pane')
local editor_pane = """ + repr(self.editor_pane) + """
local editor_window = """ + repr(self.editor_window) + """
local function tmux(...)
  local result = vim.system({'tmux', '-S', """ + repr(str(self.socket)) + """, ...}, {text = true}):wait()
  return result.code == 0 and vim.trim(result.stdout) or nil
end
local function panes(window)
  return vim.split(tmux('list-panes', '-t', window, '-F', '#{pane_id}'), '\\n')
end
local function active(window) return tmux('display-message', '-p', '-t', window, '#{pane_id}') end
local function toggle()
  local mapping = vim.fn.maparg('<leader>ot', 'n', false, true)
  assert(mapping and type(mapping.callback) == 'function', 'missing configured OpenCode toggle')
  vim.cmd.normal(' ot')
end
local function launches(count)
  assert(vim.wait(3000, function()
    return #vim.fn.readfile(""" + repr(str(self.launches)) + """) >= count
  end, 20), 'fake OpenCode did not launch ' .. count .. ' time(s)')
  return vim.fn.readfile(""" + repr(str(self.launches)) + """)
end
vim.fn.writefile({}, """ + repr(str(self.launches)) + """)
""" + checks)
        result = subprocess.run(
            [shutil.which("nvim"), "--headless", "-u", "NONE", "--noplugin", "-i", "NONE", "-l", str(script)],
            cwd=self.project, env=env or self.editor_env, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_toggle_opens_focused_pane_then_hides_and_restores_the_same_one(self):
        self.run_nvim("""
vim.cmd.cd(vim.fn.fnameescape(""" + repr(str(self.other)) + """))
vim.cmd.lcd(vim.fn.fnameescape(""" + repr(str(self.project)) + """))
toggle()
local first = panes(editor_window)
assert(#first == 2 and first[1] == editor_pane, vim.inspect(first))
local agent = first[2]
assert(active(editor_window) == agent, 'a toggled-open pane must take focus')
assert(tonumber(tmux('display-message', '-p', '-t', agent, '#{pane_left}')) > 0, 'pane must open to the right')
assert(launches(1)[1] == """ + repr(str(self.project)) + """, 'OpenCode must start in the window directory')
assert(vim.fn.getcwd(-1, -1) == """ + repr(str(self.other)) + """, 'the editor directory must not change')

tmux('select-pane', '-t', editor_pane)
toggle()
assert(#panes(editor_window) == 1, 'second toggle must hide the pane')
assert(tmux('display-message', '-p', '-t', agent, '#{pane_dead}') == '0', 'hiding must keep OpenCode running')
assert(tmux('display-message', '-p', '-t', agent, '#{window_id}') ~= editor_window)

toggle()
local restored = panes(editor_window)
assert(#restored == 2 and restored[2] == agent, 'third toggle must restore the same pane: ' .. vim.inspect(restored))
assert(active(editor_window) == agent)
assert(#launches(1) == 1, 'restoring must not relaunch OpenCode')
assert(#notices == 0, vim.inspect(notices))
""")

    def test_exited_pane_allows_a_fresh_launch(self):
        self.run_nvim("""
toggle()
local agent = panes(editor_window)[2]
launches(1)
tmux('kill-pane', '-t', agent)
toggle()
local current = panes(editor_window)
assert(#current == 2 and current[2] ~= agent, vim.inspect(current))
assert(#launches(2) == 2)
""")

    def test_start_opens_or_restores_without_taking_focus(self):
        self.run_nvim("""
pane.start()
local agent = panes(editor_window)[2]
assert(agent and active(editor_window) == editor_pane, 'start must keep the editor focused')
launches(1)
tmux('select-pane', '-t', editor_pane)
toggle()
assert(#panes(editor_window) == 1)
pane.start()
assert(panes(editor_window)[2] == agent and active(editor_window) == editor_pane)
pane.start()
assert(#panes(editor_window) == 2 and #launches(1) == 1, 'start must not open a second pane')
""")

    def test_missing_executable_reports_error_without_opening_a_pane(self):
        self.run_nvim("""
local executable = vim.fn.executable
vim.fn.executable = function(name)
  if name == 'opencode' then return 0 end
  return executable(name)
end
toggle()
assert(#panes(editor_window) == 1)
assert(#notices == 1 and notices[1].level == vim.log.levels.ERROR, vim.inspect(notices))
assert(notices[1].msg:find('install opencode', 1, true))
""")

    def test_outside_tmux_falls_back_to_the_neovim_terminal(self):
        env = {k: v for k, v in self.editor_env.items() if k not in ("TMUX", "TMUX_PANE")}
        self.run_nvim("""
toggle()
assert(vim.bo.buftype == 'terminal', 'outside tmux the toggle must open the Neovim terminal')
assert(#panes(editor_window) == 1, 'outside tmux no pane may be created')
launches(1)
""", env=env)

    def test_plugin_spec_starts_opencode_in_the_pane(self):
        self.run_nvim("""
local spec = dofile(""" + repr(str(PLUGIN)) + """)
assert(spec[1] == 'nickjvandyke/opencode.nvim', vim.inspect(spec))
spec.init()
local opts = vim.g.opencode_opts
assert(type(opts.server.start) == 'function', vim.inspect(opts))
opts.server.start()
assert(#panes(editor_window) == 2 and active(editor_window) == editor_pane)
local modes = {}
for _, key in ipairs(spec.keys) do modes[key[1]] = key.mode or 'n' end
assert(modes['<leader>oa'] and modes['<leader>os'], vim.inspect(spec.keys))
""")


if __name__ == "__main__":
    unittest.main()
