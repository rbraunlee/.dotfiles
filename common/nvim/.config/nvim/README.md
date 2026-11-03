# Neovim configuration (`common/nvim`)

This is the modular Neovim configuration in this dotfiles repository, adapted
from [Kickstart.nvim](https://github.com/nvim-lua/kickstart.nvim) and
[BraunRudolf/kickstart.nvim](https://github.com/BraunRudolf/kickstart.nvim).
`init.lua` loads `lua/config/` and the plugin specifications in `lua/plugins/`;
it is not a standalone, single-file Kickstart clone. See [LICENSE.md](LICENSE.md)
for the retained MIT license.

## Known issues

- TODO: Investigate Python package recognition and completion. Neovim reports
  unrecognized packages with red underlines and does not suggest symbols such as
  `pandas.testing.assert_frame_equal`.

## Deploy with GNU Stow

Follow the [repository setup and Stow instructions](../../../../README.md) for
cloning the *dotfiles repository* and checking for conflicts. From the repository
root, this package's dry run is `stow -n -v -t ~ -d common nvim`; after resolving
conflicts, the corresponding application is `stow -t ~ -d common nvim`.
The package mirrors `$HOME`: its `.config/nvim/` belongs at `~/.config/nvim/`.
Stow may fold that directory into a symlink or link its files individually.
These paths assume Neovim uses the default XDG config location; a different
`XDG_CONFIG_HOME` needs a matching deployment target. Do not clone Kickstart
directly into `~/.config/nvim` on top of this Stow package or delete existing
Neovim configuration, plugin data or caches to install it. Resolve any existing
config/link conflicts deliberately, keeping your own data.

## Prerequisites and first launch

- Use **Neovim >=0.12.0** (the locked `nvim-treesitter` `main` rewrite and
  `vim.lsp.config` need it), GNU Stow for deployment and `git` for plugin
  bootstrap. The first normal launch bootstraps lazy.nvim and its locked plugins
  if absent; that requires network access. Inspect status with `:Lazy`.
- Parser installation needs **tree-sitter CLI >=0.26.1** (`tree-sitter` on PATH),
  `tar`, `curl` and a C compiler (`cc`, `gcc` or `clang`). The config requests
  its configured parsers asynchronously when missing; installation is not a
  synchronous startup guarantee. Parsers include `bash`, `c`, `html`, `json`,
  `lua`, `markdown`, `markdown_inline`, `python`, `query`, `vim` and `vimdoc`.
  Markdown inline highlighting uses injections. Eligible open buffers are
  rechecked after a successful install; without a working parser their previous
  indentation stays in place. `:TSUpdate` is the configured plugin build/update
  action, not a substitute for the CLI/compiler prerequisites.
- `make` is needed to build the optional Telescope fzf-native extension; `rg`
  (ripgrep) is needed for Telescope grep and useful for file searches; `unzip`
  is an optional tool. A Nerd Font is optional for icons; `init.lua` currently
  sets `vim.g.have_nerd_font = true` before Lazy setup, so set it to `false`
  there if you do not have one. Language-specific servers/tools may need their
  own runtimes (for example, npm for JS/TS tooling).
- The config sets `clipboard=unnamedplus`: install an OS-appropriate Neovim
  clipboard provider and ensure it is available in your editor session (for
  example `wl-copy`/`wl-paste` on Wayland, `xclip`/`xsel` on X11, or `pbcopy`
  on macOS). A headless test does not prove clipboard integration. Check your
  active provider with `:checkhealth provider` if copy/paste fails.

The package health module reports on invocation of `:checkhealth`, not when
required: it checks Neovim and CLI minimums, `git`/`tar`/`curl`/compiler, and
warns for optional `make`/`rg`/`unzip`. Other health warnings can be specific
to languages/plugins you do not use; don't treat every warning as a required
installation. Mason's `ensure_installed` list provisions configured language
servers (`lua_ls`, `pyright`, `bashls`, `dockerls`, `marksman`, `jsonls`), **not**
Conform's formatter executables. `mason-tool-installer.nvim` installs
`prettier` automatically for Markdown (requires npm and network access on first
installation). Provision `stylua` for Lua and `isort` then `black` for Python
separately if you use those formats. JSON runs available `prettierd` and
`prettier` formatters in order. Black uses a 100-column option. The Ollama
integration separately requires a running local service and its configured
`codellama` model if you use it.

## Markdown formatting

Restart Neovim and let Lazy install the new plugin; Mason then installs Prettier.
Open a `.md` file and save with `:w` to format automatically, or press **Space f**
in normal mode to format manually. Prettier handles Markdown lists, tables,
spacing, and supported fenced code blocks, using project Prettier configuration
when present. The existing save-format timeout is 500 ms; if a large document
times out, use Space f to format asynchronously before saving.

Run `:ConformInfo` to check formatter availability. If installation has not
finished, check `:Mason` or run `:MasonToolsInstall`. Node.js/npm must be available
to install and run Prettier. Marksman provides language features, while Prettier
provides formatting.

## OpenCode

Install OpenCode V2 (`opencode` on PATH) to use these mappings. Nothing starts
with the editor.

| Key | Mode | Action |
| --- | --- | --- |
| `<leader>ot` | n | Open, hide or restore the OpenCode TUI |
| `<leader>oa` | n, x | Ask OpenCode, prefilled with `@this:` (selection or cursor) |
| `<leader>os` | n, x | Pick an opencode.nvim action or prompt |
| `go{motion}` / `goo` | n, x / n | Send a range / the current line |

**Inside tmux**, `<leader>ot` opens OpenCode in a tmux pane to the right of
Neovim's pane, in the invoking window's effective directory, and focuses it.
A real pane renders at native speed, and vim-tmux-navigator's Ctrl+h/j/k/l move
between Neovim and OpenCode. Toggling again moves the pane to a background tmux
window named `opencode`, which keeps the conversation running; the next toggle
brings back the same pane. When OpenCode exits, its pane closes and the next
toggle starts a new one. This is one pane per editor instance. Quitting Neovim
leaves the pane (or its background window) running; exit OpenCode to close it.

**Outside tmux**, `<leader>ot` falls back to a Neovim terminal in a right split.
There Ctrl+h/j/k/l leave terminal input and move between windows, Esc twice
leaves input mode, and `<C-\><C-n>` is the immediate native fallback.

The other mappings come from
[opencode.nvim](https://github.com/nickjvandyke/opencode.nvim), which talks to
the OpenCode background service over its local HTTP API. It sends text only
when one of these mappings is used, to the most recently updated OpenCode
session for Neovim's current directory; start or resume that session in the TUI
first. Contexts such as `@this`, `@buffer`, `@buffers`, `@diagnostics`,
`@quickfix`, `@marks` and `@visible` expand to locations or contents; files are
read from disk, so save first. If no service is running, opencode.nvim opens
the pane without taking focus. `go` replaces the rarely used built-in
`[count]go` (go to byte). Run `:checkhealth opencode` to check the connection.
OpenCode's own agent/model selection and permission prompts still apply; this
integration does not guarantee Plan mode or prevent permitted tools from
changing files. The Ollama `<leader>oo` / `<leader>oG` and Harpoon `<leader>a`
mappings remain separate.

For an owner-authorized live check with **synthetic content only**: in tmux,
open a scratch project, press `<leader>ot`, check Ctrl+h/l between the panes,
hide and restore the pane, then select a line and use `<leader>oa` with a
harmless prompt. Real-provider requests and TUI rendering are not covered by
the isolated automated tests.

## Searching and checking behavior

`<leader>sn` finds files in the *active* Neovim config, following Stow links.
`<leader>sc` finds configuration across the repository's `common`, `linux` and
`macos` package trees, resolving the checkout via the active config rather than
the current working directory or a fixed clone path. It warns rather than
searching all of HOME if that repository cannot be identified. Both pickers
retain normal ignore behavior; hidden files are included, not ignored files.
Tree-sitter highlighting and indentation attach per eligible buffer/filetype
when the matching parser is available (including `sh` via `bash`, `help` via
`vimdoc` and `query`); missing or failed parsers do not force indentation.

The package regression command, run from the repository root, is
`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/common/nvim -v`.
It exercises the configuration in isolated headless Neovim with fake plugin,
parser, search and health providers; it neither installs plugins/parsers nor
proves real parser rendering, clipboard transfer, graphical UI or macOS behavior.
Those require a separately approved live check in the target environment,
including Markdown inline injections and search in an actual Stow deployment.

## Upstream references

The original [Kickstart getting-started video](https://youtu.be/m8C0Cq9Uv9o)
and discussions on [splitting the configuration](https://github.com/nvim-lua/kickstart.nvim/issues/218)
and [multi-file layouts](https://github.com/nvim-lua/kickstart.nvim/pull/473)
and the [Kickstart modular example](https://github.com/dam9000/kickstart-modular.nvim)
remain useful background, but their standalone clone/install recipes are **not**
instructions for this Stow package. For an isolated experiment with another
Neovim config, see [`NVIM_APPNAME`](https://neovim.io/doc/user/starting.html#%24NVIM_APPNAME)
rather than replacing this package or removing its data.
