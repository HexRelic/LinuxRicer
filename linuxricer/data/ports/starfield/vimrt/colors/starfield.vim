" Copyright (c) 2026-present HexRelic
" Based on Nord Vim (https://github.com/nordtheme/vim)
" Copyright (c) 2016-present Sven Greb <development@svengreb.de>
" Starfield Terminal Theme (Void Edition) mapped to Vim
" This source code is licensed under the MIT license found in the license file.

if version > 580
  hi clear
  if exists("syntax_on")
    syntax reset
  endif
endif

let g:colors_name = "starfield"
let s:starfield_vim_version="1.0.0"
set background=dark

" --- Core Palette Mapping (Kitty to Vim) ---
let s:starfield0_gui = "#171B1F"
let s:starfield1_gui = "#3A4045"
let s:starfield2_gui = "#2E4E7E"
let s:starfield3_gui = "#7A5C7A"
let s:starfield3_gui_bright = "#9C7E9C"
let s:starfield4_gui = "#AEB4BB"
let s:starfield5_gui = "#ECEAE5"
let s:starfield6_gui = "#ECEAE5"
let s:starfield7_gui = "#7DB5AD"
let s:starfield8_gui = "#5B8C85"
let s:starfield9_gui = "#4A78A8"
let s:starfield10_gui = "#E8722A"
let s:starfield11_gui = "#A53838"
let s:starfield12_gui = "#F09A5E"
let s:starfield13_gui = "#D9B36A"
let s:starfield14_gui = "#729E86"
let s:starfield15_gui = "#95C4A8"

" --- Terminal Fallback Mapping (ANSI 16) ---
let s:starfield1_term = "8"
let s:starfield3_term = "5"
let s:starfield5_term = "15"
let s:starfield6_term = "15"
let s:starfield7_term = "14"
let s:starfield8_term = "6"
let s:starfield9_term = "12"
let s:starfield10_term = "11"
let s:starfield11_term = "1"
let s:starfield12_term = "9"
let s:starfield13_term = "3"
let s:starfield14_term = "2"
let s:starfield15_term = "10"

" --- Comment Brightness Gradient Array ---
let s:starfield3_gui_brightened = [
  \ s:starfield3_gui,
  \ "#806280",
  \ "#866886",
  \ "#8C6E8C",
  \ "#927492",
  \ "#987A98",
  \ "#9C7E9C",
  \ "#A486A4",
  \ "#AA8CAA",
  \ "#B092B0",
  \ "#B698B6",
  \ "#BC9EBC",
  \ "#C2A4C2",
  \ "#C8AAC8",
  \ "#CEB0CE",
  \ "#D4B6D4",
  \ "#DABCDA",
  \ "#E0C2E0",
  \ "#E6C8E6",
  \ "#ECCEEC",
  \ "#F2D4F2",
\ ]

" --- User Configuration Variables ---
let g:starfield_bold = get(g:, "starfield_bold", 1)
let s:bold = (g:starfield_bold == 0) ? "" : "bold,"

let g:starfield_underline = get(g:, "starfield_underline", 1)
let s:underline = (g:starfield_underline == 0) ? "NONE," : "underline,"

let g:starfield_italic = get(g:, "starfield_italic", (has("gui_running") || $TERM_ITALICS == "true"))
let s:italic = (g:starfield_italic == 0) ? "" : "italic,"

let g:starfield_italic_comments = get(g:, "starfield_italic_comments", 1)
let s:italicize_comments = (g:starfield_italic_comments == 0) ? "" : get(s:, "italic")

let g:starfield_uniform_status_lines = get(g:, "starfield_uniform_status_lines", 0)
let g:starfield_bold_vertical_split_line = get(g:, "starfield_bold_vertical_split_line", 0)

if exists("g:starfield_comment_brightness")
  echohl WarningMsg
  echomsg 'starfield: warning: Variable g:starfield_comment_brightness has been deprecated and will be removed in version 2.0.0!' .
                   \' The comment color brightness has been increased by 10% by default.' .
                   \' Please see the Starfield documentation for more details.'
  echohl None
  let g:starfield_comment_brightness = 10
endif

let g:starfield_cursor_line_number_background = get(g:, "starfield_cursor_line_number_background", 0)
let g:starfield_uniform_diff_background = get(g:, "starfield_uniform_diff_background", 0)

" --- Highlight Execution Function ---
function! s:hi(group, guifg, guibg, ctermfg, ctermbg, attr, guisp)
  let cmd = ""
  if a:guifg != ""
    let cmd = cmd . " guifg=" . a:guifg
  endif
  if a:guibg != ""
    let cmd = cmd . " guibg=" . a:guibg
  endif
  if a:ctermfg != ""
    let cmd = cmd . " ctermfg=" . a:ctermfg
  endif
  if a:ctermbg != ""
    let cmd = cmd . " ctermbg=" . a:ctermbg
  endif
  if a:attr != ""
    let cmd = cmd . " gui=" . a:attr . " cterm=" . substitute(a:attr, "undercurl", s:underline, "")
  endif
  if a:guisp != ""
    let cmd = cmd . " guisp=" . a:guisp
  endif
  if cmd != ""
    exec "hi " . a:group . cmd
  endif
endfunction

"+---------------+
"+ UI Components +
"+---------------+
"+--- Attributes ---+
call s:hi("Bold", "", "", "", "", s:bold, "")
call s:hi("Italic", "", "", "", "", s:italic, "")
call s:hi("Underline", "", "", "", "", s:underline, "")

"+--- Editor ---+
call s:hi("ColorColumn", "", s:starfield1_gui, "NONE", s:starfield1_term, "", "")
call s:hi("Cursor", s:starfield0_gui, s:starfield12_gui, "", "NONE", "", "")
call s:hi("CursorLine", "", s:starfield1_gui, "NONE", s:starfield1_term, "NONE", "")
call s:hi("Error", s:starfield4_gui, s:starfield11_gui, "", s:starfield11_term, "", "")
call s:hi("iCursor", s:starfield0_gui, s:starfield4_gui, "", "NONE", "", "")
call s:hi("LineNr", s:starfield3_gui, "NONE", s:starfield3_term, "NONE", "", "")
call s:hi("MatchParen", s:starfield12_gui, s:starfield3_gui, s:starfield12_term, s:starfield3_term, "", "")
call s:hi("NonText", s:starfield2_gui, "", s:starfield3_term, "", "", "")
call s:hi("Normal", s:starfield4_gui, s:starfield0_gui, "NONE", "NONE", "", "")
call s:hi("Pmenu", s:starfield4_gui, s:starfield2_gui, "NONE", s:starfield1_term, "NONE", "")
call s:hi("PmenuSbar", s:starfield4_gui, s:starfield2_gui, "NONE", s:starfield1_term, "", "")
call s:hi("PmenuSel", s:starfield5_gui, s:starfield3_gui, s:starfield5_term, s:starfield3_term, "", "")
call s:hi("PmenuThumb", s:starfield8_gui, s:starfield3_gui, "NONE", s:starfield3_term, "", "")
call s:hi("SpecialKey", s:starfield3_gui, "", s:starfield3_term, "", "", "")
call s:hi("SpellBad", s:starfield11_gui, s:starfield0_gui, s:starfield11_term, "NONE", "undercurl", s:starfield11_gui)
call s:hi("SpellCap", s:starfield13_gui, s:starfield0_gui, s:starfield13_term, "NONE", "undercurl", s:starfield13_gui)
call s:hi("SpellLocal", s:starfield5_gui, s:starfield0_gui, s:starfield5_term, "NONE", "undercurl", s:starfield5_gui)
call s:hi("SpellRare", s:starfield6_gui, s:starfield0_gui, s:starfield6_term, "NONE", "undercurl", s:starfield6_gui)
call s:hi("Visual", "", s:starfield2_gui, "", s:starfield1_term, "", "")
call s:hi("VisualNOS", "", s:starfield2_gui, "", s:starfield1_term, "", "")

"+- Vim 8 Terminal Colors -+
if has('terminal')
  let g:terminal_ansi_colors = [s:starfield0_gui, s:starfield11_gui, s:starfield14_gui, s:starfield13_gui, s:starfield9_gui, s:starfield15_gui, s:starfield8_gui, s:starfield5_gui, s:starfield3_gui, s:starfield11_gui, s:starfield14_gui, s:starfield13_gui, s:starfield9_gui, s:starfield15_gui, s:starfield7_gui, s:starfield6_gui]
endif

if has('nvim')
  "+- Neovim Terminal Colors -+
  let g:terminal_color_0 = s:starfield0_gui
  let g:terminal_color_1 = s:starfield11_gui
  let g:terminal_color_2 = s:starfield14_gui
  let g:terminal_color_3 = s:starfield13_gui
  let g:terminal_color_4 = s:starfield9_gui
  let g:terminal_color_5 = s:starfield15_gui
  let g:terminal_color_6 = s:starfield8_gui
  let g:terminal_color_7 = s:starfield5_gui
  let g:terminal_color_8 = s:starfield3_gui
  let g:terminal_color_9 = s:starfield11_gui
  let g:terminal_color_10 = s:starfield14_gui
  let g:terminal_color_11 = s:starfield13_gui
  let g:terminal_color_12 = s:starfield9_gui
  let g:terminal_color_13 = s:starfield15_gui
  let g:terminal_color_14 = s:starfield7_gui
  let g:terminal_color_15 = s:starfield6_gui

  "+- Neovim Support -+
  call s:hi("healthError", s:starfield11_gui, s:starfield1_gui, s:starfield11_term, s:starfield1_term, "", "")
  call s:hi("healthSuccess", s:starfield14_gui, s:starfield1_gui, s:starfield14_term, s:starfield1_term, "", "")
  call s:hi("healthWarning", s:starfield13_gui, s:starfield1_gui, s:starfield13_term, s:starfield1_term, "", "")
  call s:hi("TermCursorNC", "", s:starfield1_gui, "", s:starfield1_term, "", "")

  "+- Neovim Diagnostics API -+
  call s:hi("DiagnosticWarn", s:starfield13_gui, "", s:starfield13_term, "", "", "")
  call s:hi("DiagnosticError" , s:starfield11_gui, "", s:starfield11_term, "", "", "")
  call s:hi("DiagnosticInfo" , s:starfield8_gui, "", s:starfield8_term, "", "", "")
  call s:hi("DiagnosticHint" , s:starfield10_gui, "", s:starfield10_term, "", "", "")
  call s:hi("DiagnosticUnderlineWarn" , s:starfield13_gui, "", s:starfield13_term, "", "undercurl", "")
  call s:hi("DiagnosticUnderlineError" , s:starfield11_gui, "", s:starfield11_term, "", "undercurl", "")
  call s:hi("DiagnosticUnderlineInfo" , s:starfield8_gui, "", s:starfield8_term, "", "undercurl", "")
  call s:hi("DiagnosticUnderlineHint" , s:starfield10_gui, "", s:starfield10_term, "", "undercurl", "")

  "+- Neovim DocumentHighlight -+
  call s:hi("LspReferenceText", "", s:starfield3_gui, "", s:starfield3_term, "", "")
  call s:hi("LspReferenceRead", "", s:starfield3_gui, "", s:starfield3_term, "", "")
  call s:hi("LspReferenceWrite", "", s:starfield3_gui, "", s:starfield3_term, "", "")

  "+- Neovim LspSignatureHelp -+
  call s:hi("LspSignatureActiveParameter", s:starfield8_gui, "", s:starfield8_term, "", s:underline, "")
endif

"+--- Gutter ---+
call s:hi("CursorColumn", "", s:starfield1_gui, "NONE", s:starfield1_term, "", "")
if g:starfield_cursor_line_number_background == 0
  call s:hi("CursorLineNr", s:starfield4_gui, "", "NONE", "", "NONE", "")
else
  call s:hi("CursorLineNr", s:starfield4_gui, s:starfield1_gui, "NONE", s:starfield1_term, "NONE", "")
endif
call s:hi("Folded", s:starfield3_gui, s:starfield1_gui, s:starfield3_term, s:starfield1_term, s:bold, "")
call s:hi("FoldColumn", s:starfield3_gui, s:starfield0_gui, s:starfield3_term, "NONE", "", "")
call s:hi("SignColumn", s:starfield1_gui, s:starfield0_gui, s:starfield1_term, "NONE", "", "")

"+--- Navigation ---+
call s:hi("Directory", s:starfield8_gui, "", s:starfield8_term, "NONE", "", "")

"+--- Prompt/Status ---+
call s:hi("EndOfBuffer", s:starfield1_gui, "", s:starfield1_term, "NONE", "", "")
call s:hi("ErrorMsg", s:starfield4_gui, s:starfield11_gui, "NONE", s:starfield11_term, "", "")
call s:hi("ModeMsg", s:starfield4_gui, "", "", "", "", "")
call s:hi("MoreMsg", s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("Question", s:starfield4_gui, "", "NONE", "", "", "")
if g:starfield_uniform_status_lines == 0
  call s:hi("StatusLine", s:starfield8_gui, s:starfield3_gui, s:starfield8_term, s:starfield3_term, "NONE", "")
  call s:hi("StatusLineNC", s:starfield4_gui, s:starfield1_gui, "NONE", s:starfield1_term, "NONE", "")
  call s:hi("StatusLineTerm", s:starfield8_gui, s:starfield3_gui, s:starfield8_term, s:starfield3_term, "NONE", "")
  call s:hi("StatusLineTermNC", s:starfield4_gui, s:starfield1_gui, "NONE", s:starfield1_term, "NONE", "")
else
  call s:hi("StatusLine", s:starfield8_gui, s:starfield3_gui, s:starfield8_term, s:starfield3_term, "NONE", "")
  call s:hi("StatusLineNC", s:starfield4_gui, s:starfield3_gui, "NONE", s:starfield3_term, "NONE", "")
  call s:hi("StatusLineTerm", s:starfield8_gui, s:starfield3_gui, s:starfield8_term, s:starfield3_term, "NONE", "")
  call s:hi("StatusLineTermNC", s:starfield4_gui, s:starfield3_gui, "NONE", s:starfield3_term, "NONE", "")
endif
call s:hi("WarningMsg", s:starfield0_gui, s:starfield13_gui, s:starfield1_term, s:starfield13_term, "", "")
call s:hi("WildMenu", s:starfield8_gui, s:starfield1_gui, s:starfield8_term, s:starfield1_term, "", "")

"+--- Search ---+
call s:hi("IncSearch", s:starfield6_gui, s:starfield10_gui, s:starfield6_term, s:starfield10_term, s:underline, "")
call s:hi("Search", s:starfield1_gui, s:starfield8_gui, s:starfield1_term, s:starfield8_term, "NONE", "")

"+--- Tabs ---+
call s:hi("TabLine", s:starfield4_gui, s:starfield1_gui, "NONE", s:starfield1_term, "NONE", "")
call s:hi("TabLineFill", s:starfield4_gui, s:starfield1_gui, "NONE", s:starfield1_term, "NONE", "")
call s:hi("TabLineSel", s:starfield8_gui, s:starfield3_gui, s:starfield8_term, s:starfield3_term, "NONE", "")

"+--- Window ---+
call s:hi("Title", s:starfield4_gui, "", "NONE", "", "NONE", "")

if g:starfield_bold_vertical_split_line == 0
  call s:hi("VertSplit", s:starfield2_gui, s:starfield0_gui, s:starfield3_term, "NONE", "NONE", "")
else
  call s:hi("VertSplit", s:starfield2_gui, s:starfield1_gui, s:starfield3_term, s:starfield1_term, "NONE", "")
endif

"+----------------------+
"+ Language Base Groups +
"+----------------------+
call s:hi("Boolean", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("Character", s:starfield14_gui, "", s:starfield14_term, "", "", "")
call s:hi("Comment", s:starfield3_gui_bright, "", s:starfield3_term, "", s:italicize_comments, "")
call s:hi("Conceal", "", "NONE", "", "NONE", "", "")
call s:hi("Conditional", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("Constant", s:starfield4_gui, "", "NONE", "", "", "")
call s:hi("Decorator", s:starfield12_gui, "", s:starfield12_term, "", "", "")
call s:hi("Define", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("Delimiter", s:starfield6_gui, "", s:starfield6_term, "", "", "")
call s:hi("Exception", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("Float", s:starfield15_gui, "", s:starfield15_term, "", "", "")
call s:hi("Function", s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("Identifier", s:starfield4_gui, "", "NONE", "", "NONE", "")
call s:hi("Include", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("Keyword", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("Label", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("Number", s:starfield15_gui, "", s:starfield15_term, "", "", "")
call s:hi("Operator", s:starfield9_gui, "", s:starfield9_term, "", "NONE", "")
call s:hi("PreProc", s:starfield9_gui, "", s:starfield9_term, "", "NONE", "")
call s:hi("Repeat", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("Special", s:starfield4_gui, "", "NONE", "", "", "")
call s:hi("SpecialChar", s:starfield13_gui, "", s:starfield13_term, "", "", "")
call s:hi("SpecialComment", s:starfield8_gui, "", s:starfield8_term, "", s:italicize_comments, "")
call s:hi("Statement", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("StorageClass", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("String", s:starfield14_gui, "", s:starfield14_term, "", "", "")
call s:hi("Structure", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("Tag", s:starfield4_gui, "", "", "", "", "")
call s:hi("Todo", s:starfield13_gui, "NONE", s:starfield13_term, "NONE", "", "")
call s:hi("Type", s:starfield9_gui, "", s:starfield9_term, "", "NONE", "")
call s:hi("Typedef", s:starfield9_gui, "", s:starfield9_term, "", "", "")
hi! link Annotation Decorator
hi! link Macro Define
hi! link PreCondit PreProc
hi! link Variable Identifier

"+-----------+
"+ Languages +
"+-----------+
call s:hi("asciidocAttributeEntry", s:starfield10_gui, "", s:starfield10_term, "", "", "")
call s:hi("asciidocAttributeList", s:starfield10_gui, "", s:starfield10_term, "", "", "")
call s:hi("asciidocAttributeRef", s:starfield10_gui, "", s:starfield10_term, "", "", "")
call s:hi("asciidocHLabel", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("asciidocListingBlock", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("asciidocMacroAttributes", s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("asciidocOneLineTitle", s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("asciidocPassthroughBlock", s:starfield9_gui, "", s:starfield9_term, "", "", "")
call s:hi("asciidocQuotedMonospaced", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("asciidocTriplePlusPassthrough", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link asciidocAdmonition Keyword
hi! link asciidocAttributeRef markdownH1
hi! link asciidocBackslash Keyword
hi! link asciidocMacro Keyword
hi! link asciidocQuotedBold Bold
hi! link asciidocQuotedEmphasized Italic
hi! link asciidocQuotedMonospaced2 asciidocQuotedMonospaced
hi! link asciidocQuotedUnconstrainedBold asciidocQuotedBold
hi! link asciidocQuotedUnconstrainedEmphasized asciidocQuotedEmphasized
hi! link asciidocURL markdownLinkText

call s:hi("awkCharClass", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("awkPatterns", s:starfield9_gui, "", s:starfield9_term, "", s:bold, "")
hi! link awkArrayElement Identifier
hi! link awkBoolLogic Keyword
hi! link awkBrktRegExp SpecialChar
hi! link awkComma Delimiter
hi! link awkExpression Keyword
hi! link awkFieldVars Identifier
hi! link awkLineSkip Keyword
hi! link awkOperator Operator
hi! link awkRegExp SpecialChar
hi! link awkSearch Keyword
hi! link awkSemicolon Delimiter
hi! link awkSpecialCharacter SpecialChar
hi! link awkSpecialPrintf SpecialChar
hi! link awkVariables Identifier

call s:hi("cIncluded", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link cOperator Operator
hi! link cPreCondit PreCondit
hi! link cConstant Type

call s:hi("cmakeGeneratorExpression", s:starfield10_gui, "", s:starfield10_term, "", "", "")

hi! link csPreCondit PreCondit
hi! link csType Type
hi! link csXmlTag SpecialComment

call s:hi("cssAttributeSelector", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("cssDefinition", s:starfield7_gui, "", s:starfield7_term, "", "NONE", "")
call s:hi("cssIdentifier", s:starfield7_gui, "", s:starfield7_term, "", s:underline, "")
call s:hi("cssStringQ", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link cssAttr Keyword
hi! link cssBraces Delimiter
hi! link cssClassName cssDefinition
hi! link cssColor Number
hi! link cssProp cssDefinition
hi! link cssPseudoClass cssDefinition
hi! link cssPseudoClassId cssPseudoClass
hi! link cssVendor Keyword

call s:hi("dosiniHeader", s:starfield8_gui, "", s:starfield8_term, "", "", "")
hi! link dosiniLabel Type

call s:hi("dtBooleanKey", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("dtExecKey", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("dtLocaleKey", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("dtNumericKey", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("dtTypeKey", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link dtDelim Delimiter
hi! link dtLocaleValue Keyword
hi! link dtTypeValue Keyword

if g:starfield_uniform_diff_background == 0
  call s:hi("DiffAdd", s:starfield14_gui, s:starfield0_gui, s:starfield14_term, "NONE", "inverse", "")
  call s:hi("DiffChange", s:starfield13_gui, s:starfield0_gui, s:starfield13_term, "NONE", "inverse", "")
  call s:hi("DiffDelete", s:starfield11_gui, s:starfield0_gui, s:starfield11_term, "NONE", "inverse", "")
  call s:hi("DiffText", s:starfield9_gui, s:starfield0_gui, s:starfield9_term, "NONE", "inverse", "")
else
  call s:hi("DiffAdd", s:starfield14_gui, s:starfield1_gui, s:starfield14_term, s:starfield1_term, "", "")
  call s:hi("DiffChange", s:starfield13_gui, s:starfield1_gui, s:starfield13_term, s:starfield1_term, "", "")
  call s:hi("DiffDelete", s:starfield11_gui, s:starfield1_gui, s:starfield11_term, s:starfield1_term, "", "")
  call s:hi("DiffText", s:starfield9_gui, s:starfield1_gui, s:starfield9_term, s:starfield1_term, "", "")
endif
hi! link diffAdded DiffAdd
hi! link diffChanged DiffChange
hi! link diffRemoved DiffDelete

call s:hi("elixirModuleDeclaration", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("elixirAlias", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("elixirAtom", s:starfield6_gui, "", s:starfield6_term, "", s:bold, "")

call s:hi("gitconfigVariable", s:starfield7_gui, "", s:starfield7_term, "", "", "")

call s:hi("goBuiltins", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link goConstants Keyword

call s:hi("gomodVersion", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("gomodGoVersion", s:starfield8_gui, "", s:starfield8_term, "", "", "")

call s:hi("helpBar", s:starfield3_gui, "", s:starfield3_term, "", "", "")
call s:hi("helpHyperTextJump", s:starfield8_gui, "", s:starfield8_term, "", s:underline, "")

call s:hi("htmlArg", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("htmlLink", s:starfield4_gui, "", "", "", "NONE", "NONE")
hi! link htmlBold Bold
hi! link htmlEndTag htmlTag
hi! link htmlItalic Italic
hi! link htmlH1 markdownH1
hi! link htmlH2 markdownH1
hi! link htmlH3 markdownH1
hi! link htmlH4 markdownH1
hi! link htmlH5 markdownH1
hi! link htmlH6 markdownH1
hi! link htmlSpecialChar SpecialChar
hi! link htmlTag Keyword
hi! link htmlTagN htmlTag

call s:hi("javaDocTags", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link javaCommentTitle Comment
hi! link javaScriptBraces Delimiter
hi! link javaScriptIdentifier Keyword
hi! link javaScriptNumber Number

call s:hi("jsonKeyword", s:starfield7_gui, "", s:starfield7_term, "", "", "")

call s:hi("lessClass", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link lessAmpersand Keyword
hi! link lessCssAttribute Delimiter
hi! link lessFunction Function
hi! link cssSelectorOp Keyword

hi! link lispAtomBarSymbol SpecialChar
hi! link lispAtomList SpecialChar
hi! link lispAtomMark Keyword
hi! link lispBarSymbol SpecialChar
hi! link lispFunc Function

hi! link luaFunc Function

call s:hi("markdownBlockquote", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("markdownCode", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("markdownCodeDelimiter", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("markdownFootnote", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("markdownId", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("markdownIdDeclaration", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("markdownH1", s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("markdownLinkText", s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("markdownUrl", s:starfield4_gui, "", "NONE", "", "NONE", "")
hi! link markdownBold Bold
hi! link markdownBoldDelimiter Keyword
hi! link markdownFootnoteDefinition markdownFootnote
hi! link markdownH2 markdownH1
hi! link markdownH3 markdownH1
hi! link markdownH4 markdownH1
hi! link markdownH5 markdownH1
hi! link markdownH6 markdownH1
hi! link markdownIdDelimiter Keyword
hi! link markdownItalic Italic
hi! link markdownItalicDelimiter Keyword
hi! link markdownLinkDelimiter Keyword
hi! link markdownLinkTextDelimiter Keyword
hi! link markdownListMarker Keyword
hi! link markdownRule Keyword
hi! link markdownHeadingDelimiter Keyword

call s:hi("perlPackageDecl", s:starfield7_gui, "", s:starfield7_term, "", "", "")

call s:hi("phpClasses", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("phpDocTags", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link phpDocCustomTags phpDocTags
hi! link phpMemberSelector Keyword

call s:hi("podCmdText", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("podVerbatimLine", s:starfield4_gui, "", "NONE", "", "", "")
hi! link podFormat Keyword

hi! link pythonBuiltin Type
hi! link pythonEscape SpecialChar

call s:hi("rubyConstant", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("rubySymbol", s:starfield6_gui, "", s:starfield6_term, "", s:bold, "")
hi! link rubyAttribute Identifier
hi! link rubyBlockParameterList Operator
hi! link rubyInterpolationDelimiter Keyword
hi! link rubyKeywordAsMethod Function
hi! link rubyLocalVariableOrMethod Function
hi! link rubyPseudoVariable Keyword
hi! link rubyRegexp SpecialChar

call s:hi("rustAttribute", s:starfield10_gui, "", s:starfield10_term, "", "", "")
call s:hi("rustEnum", s:starfield7_gui, "", s:starfield7_term, "", s:bold, "")
call s:hi("rustMacro", s:starfield8_gui, "", s:starfield8_term, "", s:bold, "")
call s:hi("rustModPath", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("rustPanic", s:starfield9_gui, "", s:starfield9_term, "", s:bold, "")
call s:hi("rustTrait", s:starfield7_gui, "", s:starfield7_term, "", s:italic, "")
hi! link rustCommentLineDoc Comment
hi! link rustDerive rustAttribute
hi! link rustEnumVariant rustEnum
hi! link rustEscape SpecialChar
hi! link rustQuestionMark Keyword

call s:hi("sassClass", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("sassId", s:starfield7_gui, "", s:starfield7_term, "", s:underline, "")
hi! link sassAmpersand Keyword
hi! link sassClassChar Delimiter
hi! link sassControl Keyword
hi! link sassControlLine Keyword
hi! link sassExtend Keyword
hi! link sassFor Keyword
hi! link sassFunctionDecl Keyword
hi! link sassFunctionName Function
hi! link sassidChar sassId
hi! link sassInclude SpecialChar
hi! link sassMixinName Function
hi! link sassMixing SpecialChar
hi! link sassReturn Keyword

hi! link shCmdParenRegion Delimiter
hi! link shCmdSubRegion Delimiter
hi! link shDerefSimple Identifier
hi! link shDerefVar Identifier

hi! link sqlKeyword Keyword
hi! link sqlSpecial Keyword

call s:hi("vimAugroup", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("vimMapRhs", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("vimNotation", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link vimFunc Function
hi! link vimFunction Function
hi! link vimUserFunc Function

call s:hi("xmlAttrib", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("xmlCdataStart", s:starfield3_gui_bright, "", s:starfield3_term, "", s:bold, "")
call s:hi("xmlNamespace", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link xmlAttribPunct Delimiter
hi! link xmlCdata Comment
hi! link xmlCdataCdata xmlCdataStart
hi! link xmlCdataEnd xmlCdataStart
hi! link xmlEndTag xmlTagName
hi! link xmlProcessingDelim Keyword
hi! link xmlTagName Keyword

call s:hi("yamlBlockMappingKey", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link yamlBool Keyword
hi! link yamlDocumentStart Keyword

"+----------------+
"+ Plugin Support +
"+----------------+
"+--- UI ---+
call s:hi("ALEWarningSign", s:starfield13_gui, "", s:starfield13_term, "", "", "")
call s:hi("ALEErrorSign" , s:starfield11_gui, "", s:starfield11_term, "", "", "")
call s:hi("ALEWarning" , s:starfield13_gui, "", s:starfield13_term, "", "undercurl", "")
call s:hi("ALEError" , s:starfield11_gui, "", s:starfield11_term, "", "undercurl", "")

call s:hi("CocWarningHighlight" , s:starfield13_gui, "", s:starfield13_term, "", "undercurl", "")
call s:hi("CocErrorHighlight" , s:starfield11_gui, "", s:starfield11_term, "", "undercurl", "")
call s:hi("CocWarningSign", s:starfield13_gui, "", s:starfield13_term, "", "", "")
call s:hi("CocErrorSign" , s:starfield11_gui, "", s:starfield11_term, "", "", "")
call s:hi("CocInfoSign" , s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("CocHintSign" , s:starfield10_gui, "", s:starfield10_term, "", "", "")

if has('nvim')
  call s:hi("LspCodeLens", s:starfield3_gui_bright, "", s:starfield3_term, "", "", "")
  if has("nvim-0.5")
    call s:hi("LspDiagnosticsDefaultWarning", s:starfield13_gui, "", s:starfield13_term, "", "", "")
    call s:hi("LspDiagnosticsDefaultError" , s:starfield11_gui, "", s:starfield11_term, "", "", "")
    call s:hi("LspDiagnosticsDefaultInformation" , s:starfield8_gui, "", s:starfield8_term, "", "", "")
    call s:hi("LspDiagnosticsDefaultHint" , s:starfield10_gui, "", s:starfield10_term, "", "", "")
    call s:hi("LspDiagnosticsUnderlineWarning" , s:starfield13_gui, "", s:starfield13_term, "", "undercurl", "")
    call s:hi("LspDiagnosticsUnderlineError" , s:starfield11_gui, "", s:starfield11_term, "", "undercurl", "")
    call s:hi("LspDiagnosticsUnderlineInformation" , s:starfield8_gui, "", s:starfield8_term, "", "undercurl", "")
    call s:hi("LspDiagnosticsUnderlineHint" , s:starfield10_gui, "", s:starfield10_term, "", "undercurl", "")
  endif
  hi! link GitSignsCurrentLineBlame Comment
endif

call s:hi("GitGutterAdd", s:starfield14_gui, "", s:starfield14_term, "", "", "")
call s:hi("GitGutterChange", s:starfield13_gui, "", s:starfield13_term, "", "", "")
call s:hi("GitGutterChangeDelete", s:starfield11_gui, "", s:starfield11_term, "", "", "")
call s:hi("GitGutterDelete", s:starfield11_gui, "", s:starfield11_term, "", "", "")

call s:hi("SignifySignAdd", s:starfield14_gui, "", s:starfield14_term, "", "", "")
call s:hi("SignifySignChange", s:starfield13_gui, "", s:starfield13_term, "", "", "")
call s:hi("SignifySignChangeDelete", s:starfield11_gui, "", s:starfield11_term, "", "", "")
call s:hi("SignifySignDelete", s:starfield11_gui, "", s:starfield11_term, "", "", "")

hi! link Sneak Search

call s:hi("gitcommitDiscardedFile", s:starfield11_gui, "", s:starfield11_term, "", "", "")
call s:hi("gitcommitUntrackedFile", s:starfield11_gui, "", s:starfield11_term, "", "", "")
call s:hi("gitcommitSelectedFile", s:starfield14_gui, "", s:starfield14_term, "", "", "")

call s:hi("jediFunction", s:starfield4_gui, s:starfield3_gui, "", s:starfield3_term, "", "")
call s:hi("jediFat", s:starfield8_gui, s:starfield3_gui, s:starfield8_term, s:starfield3_term, s:underline.s:bold, "")

call s:hi("NERDTreeExecFile", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link NERDTreeDirSlash Keyword
hi! link NERDTreeHelp Comment

hi! link CtrlPMatch Keyword
hi! link CtrlPBufferHid Normal

call s:hi("ClapDir", s:starfield4_gui, "", "", "", "", "")
call s:hi("ClapDisplay", s:starfield4_gui, s:starfield1_gui, "", s:starfield1_term, "", "")
call s:hi("ClapFile", s:starfield4_gui, "", "", "NONE", "", "")
call s:hi("ClapMatches", s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("ClapNoMatchesFound", s:starfield13_gui, "", s:starfield13_term, "", "", "")
call s:hi("ClapSelected", s:starfield7_gui, "", s:starfield7_term, "", s:bold, "")
call s:hi("ClapSelectedSign", s:starfield9_gui, "", s:starfield9_term, "", "", "")
let s:clap_matches = [
        \ [s:starfield8_gui,  s:starfield8_term] ,
        \ [s:starfield9_gui,  s:starfield9_term] ,
        \ [s:starfield10_gui, s:starfield10_term] ,
        \ ]
for s:starfield_clap_match_i in range(1,12)
  let clap_match_color = s:clap_matches[s:starfield_clap_match_i % len(s:clap_matches) - 1]
  call s:hi("ClapMatches" . s:starfield_clap_match_i, clap_match_color[0], "", clap_match_color[1], "", "", "")
  call s:hi("ClapFuzzyMatches" . s:starfield_clap_match_i, clap_match_color[0], "", clap_match_color[1], "", "", "")
endfor
unlet s:starfield_clap_match_i
hi! link ClapCurrentSelection PmenuSel
hi! link ClapCurrentSelectionSign ClapSelectedSign
hi! link ClapInput Pmenu
hi! link ClapPreview Pmenu
hi! link ClapProviderAbout ClapDisplay
hi! link ClapProviderColon Type
hi! link ClapProviderId Type

call s:hi("IndentGuidesEven", "", s:starfield1_gui, "", s:starfield1_term, "", "")
call s:hi("IndentGuidesOdd", "", s:starfield2_gui, "", s:starfield3_term, "", "")

call s:hi("plugDeleted", s:starfield11_gui, "", "", s:starfield11_term, "", "")

call s:hi("SignatureMarkText", s:starfield8_gui, "", s:starfield8_term, "", "", "")

call s:hi("StartifyFile", s:starfield6_gui, "", s:starfield6_term, "", "", "")
call s:hi("StartifyFooter", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("StartifyHeader", s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("StartifyNumber", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("StartifyPath", s:starfield8_gui, "", s:starfield8_term, "", "", "")
hi! link StartifyBracket Delimiter
hi! link StartifySlash Normal
hi! link StartifySpecial Comment

"+--- Languages ---+
call s:hi("haskellPreProc", s:starfield10_gui, "", s:starfield10_term, "", "", "")
call s:hi("haskellType", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link haskellPragma haskellPreProc

call s:hi("jsGlobalNodeObjects", s:starfield8_gui, "", s:starfield8_term, "", s:italic, "")
hi! link jsBrackets Delimiter
hi! link jsFuncCall Function
hi! link jsFuncParens Delimiter
hi! link jsThis Keyword
hi! link jsNoise Delimiter
hi! link jsPrototype Keyword
hi! link jsRegexpString SpecialChar

call s:hi("pandocDefinitionBlockTerm", s:starfield7_gui, "", s:starfield7_term, "", s:italic, "")
call s:hi("pandocTableDelims", s:starfield3_gui, "", s:starfield3_term, "", "", "")
hi! link pandocAtxHeader markdownH1
hi! link pandocBlockQuote markdownBlockquote
hi! link pandocCiteAnchor Operator
hi! link pandocCiteKey pandocReferenceLabel
hi! link pandocDefinitionBlockMark Operator
hi! link pandocEmphasis markdownItalic
hi! link pandocFootnoteID pandocReferenceLabel
hi! link pandocFootnoteIDHead markdownLinkDelimiter
hi! link pandocFootnoteIDTail pandocFootnoteIDHead
hi! link pandocGridTableDelims pandocTableDelims
hi! link pandocGridTableHeader pandocTableDelims
hi! link pandocOperator Operator
hi! link pandocPipeTableDelims pandocTableDelims
hi! link pandocReferenceDefinition pandocReferenceLabel
hi! link pandocReferenceLabel markdownLinkText
hi! link pandocReferenceURL markdownUrl
hi! link pandocSimpleTableHeader pandocAtxHeader
hi! link pandocStrong markdownBold
hi! link pandocTableHeaderWord pandocAtxHeader
hi! link pandocUListItemBullet Operator

if has('nvim')
  hi! link TSAnnotation Annotation
  hi! link TSConstBuiltin Constant
  hi! link TSConstructor Function
  hi! link TSEmphasis Italic
  hi! link TSFuncBuiltin Function
  hi! link TSFuncMacro Function
  hi! link TSStringRegex SpecialChar
  hi! link TSStrong Bold
  hi! link TSStructure Structure
  hi! link TSTagDelimiter TSTag
  hi! link TSUnderline Underline
  hi! link TSVariable Variable
  hi! link TSVariableBuiltin Keyword
endif

call s:hi("typescriptBOMWindowMethod", s:starfield8_gui, "", s:starfield8_term, "", s:italic, "")
call s:hi("typescriptClassName", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("typescriptDecorator", s:starfield12_gui, "", s:starfield12_term, "", "", "")
call s:hi("typescriptInterfaceName", s:starfield7_gui, "", s:starfield7_term, "", s:bold, "")
call s:hi("typescriptRegexpString", s:starfield13_gui, "", s:starfield13_term, "", "", "")
call s:hi("tsxAttrib", s:starfield7_gui, "", s:starfield7_term, "", "", "")
hi! link typescriptOperator Operator
hi! link typescriptBinaryOp Operator
hi! link typescriptAssign Operator
hi! link typescriptMember Identifier
hi! link typescriptDOMStorageMethod Identifier
hi! link typescriptArrowFuncArg Identifier
hi! link typescriptGlobal typescriptClassName
hi! link typescriptBOMWindowProp Function
hi! link typescriptArrowFuncDef Function
hi! link typescriptAliasDeclaration Function
hi! link typescriptPredefinedType Type
hi! link typescriptTypeReference typescriptClassName
hi! link typescriptTypeAnnotation Structure
hi! link typescriptDocNamedParamType SpecialComment
hi! link typescriptDocNotation Keyword
hi! link typescriptDocTags Keyword
hi! link typescriptImport Keyword
hi! link typescriptExport Keyword
hi! link typescriptTry Keyword
hi! link typescriptVariable Keyword
hi! link typescriptBraces Normal
hi! link typescriptObjectLabel Normal
hi! link typescriptCall Normal
hi! link typescriptClassHeritage typescriptClassName
hi! link typescriptFuncTypeArrow Structure
hi! link typescriptMemberOptionality Structure
hi! link typescriptNodeGlobal typescriptGlobal
hi! link typescriptTypeBrackets Structure
hi! link tsxEqual Operator
hi! link tsxIntrinsicTagName htmlTag
hi! link tsxTagName tsxIntrinsicTagName

call s:hi("mkdCode", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("mkdFootnote", s:starfield8_gui, "", s:starfield8_term, "", "", "")
call s:hi("mkdRule", s:starfield10_gui, "", s:starfield10_term, "", "", "")
call s:hi("mkdLineBreak", s:starfield9_gui, "", s:starfield9_term, "", "", "")
hi! link mkdBold Bold
hi! link mkdItalic Italic
hi! link mkdString Keyword
hi! link mkdCodeStart mkdCode
hi! link mkdCodeEnd mkdCode
hi! link mkdBlockquote Comment
hi! link mkdListItem Keyword
hi! link mkdListItemLine Normal
hi! link mkdFootnotes mkdFootnote
hi! link mkdLink markdownLinkText
hi! link mkdURL markdownUrl
hi! link mkdInlineURL mkdURL
hi! link mkdID Identifier
hi! link mkdLinkDef mkdLink
hi! link mkdLinkDefTarget mkdURL
hi! link mkdLinkTitle mkdInlineURL
hi! link mkdDelimiter Keyword

call s:hi("phpClass", s:starfield7_gui, "", s:starfield7_term, "", "", "")
call s:hi("phpClassImplements", s:starfield7_gui, "", s:starfield7_term, "", s:bold, "")
hi! link phpClassExtends phpClass
hi! link phpFunction Function
hi! link phpMethod Function
hi! link phpUseClass phpClass

if !exists("g:vimwiki_hl_headers") || g:vimwiki_hl_headers == 0
  for s:i in range(1,6)
    call s:hi("VimwikiHeader".s:i, s:starfield8_gui, "", s:starfield8_term, "", s:bold, "")
  endfor
else
  let s:vimwiki_hcolor_guifg = [s:starfield7_gui, s:starfield8_gui, s:starfield9_gui, s:starfield10_gui, s:starfield14_gui, s:starfield15_gui]
  let s:vimwiki_hcolor_ctermfg = [s:starfield7_term, s:starfield8_term, s:starfield9_term, s:starfield10_term, s:starfield14_term, s:starfield15_term]
  for s:i in range(1,6)
    call s:hi("VimwikiHeader".s:i, s:vimwiki_hcolor_guifg[s:i-1] , "", s:vimwiki_hcolor_ctermfg[s:i-1], "", s:bold, "")
  endfor
endif
call s:hi("VimwikiLink", s:starfield8_gui, "", s:starfield8_term, "", s:underline, "")
hi! link VimwikiHeaderChar markdownHeadingDelimiter
hi! link VimwikiHR Keyword
hi! link VimwikiList markdownListMarker

call s:hi("yamlKey", s:starfield7_gui, "", s:starfield7_term, "", "", "")

"+------------+
"+ Public API +
"+------------+
function! StarfieldPalette() abort
  let ret = {}
  for color in range(16)
    execute 'let ret["starfield'.color.'"] = s:starfield'.color.'_gui'
  endfor
  let ret["starfield3_bright"] = s:starfield3_gui_bright
  return ret
endfunction
