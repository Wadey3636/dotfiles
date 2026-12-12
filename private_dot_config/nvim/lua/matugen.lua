 local M = {}

function M.setup()
  require('base16-colorscheme').setup({
    base00 = '#0a1a34',
    base01 = '#0d2345',
    base02 = '#102c56',
    base03 = '#606670',
    base04 = '#afb2b6',
    base05 = '#f2f2f3',
    base06 = '#f2f2f3',
    base07 = '#f2f2f3',
    base08 = '#fd4663',
    base09 = '#a753df',
    base0A = '#6153df',
    base0B = '#6799e4',
    base0C = '#c893eb',
    base0D = '#93b6ec',
    base0E = '#9c93eb',
    base0F = '#c3bef4',
  })

  local hi = function(group, opts)
    vim.api.nvim_set_hl(0, group, opts)
  end

  -- telescope.nvim
  hi('TelescopeNormal',         { fg = '#f2f2f3',          bg = '#0a1a34' })
  hi('TelescopeBorder',         { fg = '#606670',             bg = '#0a1a34' })
  hi('TelescopePromptNormal',   { fg = '#f2f2f3',          bg = '#0a1a34' })
  hi('TelescopePromptBorder',   { fg = '#606670',             bg = '#0a1a34' })
  hi('TelescopePromptPrefix',   { fg = '#6799e4',             bg = '#0a1a34' })
  hi('TelescopePromptCounter',  { fg = '#afb2b6',  bg = '#0a1a34' })
  hi('TelescopePromptTitle',    { fg = '#0a1a34',             bg = '#6799e4' })
  hi('TelescopePreviewTitle',   { fg = '#0a1a34',             bg = '#6153df' })
  hi('TelescopeResultsTitle',   { fg = '#0a1a34',             bg = '#a753df' })
  hi('TelescopeSelection',      { fg = '#f2f2f3',          bg = '#102c56' })
  hi('TelescopeSelectionCaret', { fg = '#6799e4',             bg = '#102c56' })
  hi('TelescopeMatching',       { fg = '#6799e4',             bold = true })

  -- mini.pick
  hi('MiniPickNormal',         { fg = '#f2f2f3',          bg = '#0a1a34' })
  hi('MiniPickBorder',         { fg = '#606670',             bg = '#0a1a34' })
  hi('MiniPickPrompt',   { fg = '#f2f2f3',          bg = '#0a1a34' })
  hi('MiniPickPromptPrefix',   { fg = '#6799e4',             bg = '#0a1a34' })
  hi('MiniPickBorderText',    { fg = '#0a1a34',             bg = '#6799e4' })
  hi('MiniPickMatchCurrent',      { fg = '#f2f2f3',          bg = '#102c56' })
  hi('MiniPickPromptCaret', { fg = '#6799e4',             bg = '#102c56' })
  hi('MiniPickMatchRanges',       { fg = '#6799e4',             bold = true })
end

-- Register a signal handler for SIGUSR1 (matugen updates).
-- The handler re-requires this module, which re-runs the code below, so the
-- previous handle is stopped first; otherwise handlers double on every signal.
if _G.__matugen_signal then
  _G.__matugen_signal:stop()
  _G.__matugen_signal:close()
end

local signal = vim.uv.new_signal()
_G.__matugen_signal = signal
signal:start(
  'sigusr1',
  vim.schedule_wrap(function()
    package.loaded['matugen'] = nil
    require('matugen').setup()
  end)
)

return M
