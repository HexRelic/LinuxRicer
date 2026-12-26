" Starfield Void airline theme
" Theme: Starfield Void Edition
" Surface: vim-airline statusline
" Source contract: Starfield-Theme-Comprehensive-README.md
"
" This file is intentionally self-contained.
" It has no network access, no shell execution, and no remote loading.

if !exists('*airline#themes#generate_color_map')
  finish
endif

let s:save_cpo = &cpoptions
set cpoptions&vim

" Canonical Starfield Void palette fallback.
" The first value is GUI hex.
" The second value is a 256-colour terminal approximation.
let s:colors = {
      \ 'void':        ['#171B1F', 234],
      \ 'card':        ['#191D21', 234],
      \ 'panel':       ['#1E2226', 235],
      \ 'well':        ['#23282D', 236],
      \ 'hairline':    ['#3A4045', 238],
      \ 'text':        ['#ECEAE5', 255],
      \ 'dim':         ['#AEB4BB', 249],
      \ 'faint':       ['#848C94', 245],
      \ 'orange':      ['#E8722A', 166],
      \ 'orange_deep': ['#F09A5E', 216],
      \ 'gold':        ['#D9B36A', 179],
      \ 'navy':        ['#2E4E7E', 24],
      \ 'crimson':     ['#A53838', 88],
      \ 'green':       ['#729E86', 108],
      \ 'blue':        ['#4A78A8', 67],
      \ 'teal':        ['#7DB5AD', 109],
      \ 'teal_deep':   ['#5B8C85', 66],
      \ 'comment':     ['#9C7E9C', 139],
      \ }

" If the Starfield colorscheme exposes StarfieldPalette(), prefer its GUI values.
" This keeps the airline theme aligned with the colorscheme if both are loaded.
function! s:sync_with_starfield_colorscheme() abort
  if !exists('*StarfieldPalette')
    return
  endif

  let l:p = StarfieldPalette()

  let s:colors.void[0]        = get(l:p, 'starfield0',  s:colors.void[0])
  let s:colors.hairline[0]    = get(l:p, 'starfield1',  s:colors.hairline[0])
  let s:colors.navy[0]        = get(l:p, 'starfield2',  s:colors.navy[0])
  let s:colors.dim[0]         = get(l:p, 'starfield4',  s:colors.dim[0])
  let s:colors.text[0]        = get(l:p, 'starfield5',  s:colors.text[0])
  let s:colors.teal[0]        = get(l:p, 'starfield7',  s:colors.teal[0])
  let s:colors.teal_deep[0]   = get(l:p, 'starfield8',  s:colors.teal_deep[0])
  let s:colors.blue[0]        = get(l:p, 'starfield9',  s:colors.blue[0])
  let s:colors.orange[0]      = get(l:p, 'starfield10', s:colors.orange[0])
  let s:colors.crimson[0]     = get(l:p, 'starfield11', s:colors.crimson[0])
  let s:colors.orange_deep[0] = get(l:p, 'starfield12', s:colors.orange_deep[0])
  let s:colors.gold[0]        = get(l:p, 'starfield13', s:colors.gold[0])
  let s:colors.green[0]       = get(l:p, 'starfield14', s:colors.green[0])
  let s:colors.comment[0]     = get(l:p, 'starfield3_bright', s:colors.comment[0])
endfunction

call s:sync_with_starfield_colorscheme()

" Helper for airline segment lists.
" Airline expects [guifg, guibg, ctermfg, ctermbg, attr].
function! s:segment(fg, bg, ...) abort
  let l:attr = a:0 > 0 ? a:1 : ''
  return [a:fg[0], a:bg[0], a:fg[1], a:bg[1], l:attr]
endfunction

" Normal mode:
" Gold is state. Void on gold is the load-bearing gold composite.
let s:N1 = s:segment(s:colors.void, s:colors.gold, 'bold')
let s:N2 = s:segment(s:colors.text, s:colors.panel)
let s:N3 = s:segment(s:colors.dim,  s:colors.card)

" Insert mode:
" Orange is fill only. Void on orange is the correct composite.
let s:I1 = s:segment(s:colors.void, s:colors.orange, 'bold')
let s:I2 = s:segment(s:colors.text, s:colors.panel)
let s:I3 = s:segment(s:colors.dim,  s:colors.card)

" Replace mode:
" Crimson is destructive or dangerous state.
let s:R1 = s:segment(s:colors.text, s:colors.crimson, 'bold')
let s:R2 = s:segment(s:colors.text, s:colors.panel)
let s:R3 = s:segment(s:colors.dim,  s:colors.card)

" Visual mode:
" Navy is selection.
let s:V1 = s:segment(s:colors.text, s:colors.navy, 'bold')
let s:V2 = s:segment(s:colors.text, s:colors.panel)
let s:V3 = s:segment(s:colors.dim,  s:colors.card)

" Terminal mode:
" Teal is type-safe and distinct from normal editing modes.
let s:T1 = s:segment(s:colors.void, s:colors.teal, 'bold')
let s:T2 = s:segment(s:colors.text, s:colors.panel)
let s:T3 = s:segment(s:colors.dim,  s:colors.card)

" Command mode:
" Deep orange is the type-safe orange variant.
let s:C1 = s:segment(s:colors.void, s:colors.orange_deep, 'bold')
let s:C2 = s:segment(s:colors.text, s:colors.panel)
let s:C3 = s:segment(s:colors.dim,  s:colors.card)

" Inactive mode:
" Inactive statuslines must recede.
let s:IA1 = s:segment(s:colors.dim,   s:colors.card)
let s:IA2 = s:segment(s:colors.faint, s:colors.void)
let s:IA3 = s:segment(s:colors.faint, s:colors.void)

let g:airline#themes#starfield_void#palette = {}

let g:airline#themes#starfield_void#palette.normal =
      \ airline#themes#generate_color_map(s:N1, s:N2, s:N3)

let g:airline#themes#starfield_void#palette.insert =
      \ airline#themes#generate_color_map(s:I1, s:I2, s:I3)

let g:airline#themes#starfield_void#palette.replace =
      \ airline#themes#generate_color_map(s:R1, s:R2, s:R3)

let g:airline#themes#starfield_void#palette.visual =
      \ airline#themes#generate_color_map(s:V1, s:V2, s:V3)

let g:airline#themes#starfield_void#palette.terminal =
      \ airline#themes#generate_color_map(s:T1, s:T2, s:T3)

let g:airline#themes#starfield_void#palette.command =
      \ airline#themes#generate_color_map(s:C1, s:C2, s:C3)

let g:airline#themes#starfield_void#palette.inactive =
      \ airline#themes#generate_color_map(s:IA1, s:IA2, s:IA3)

" Modified buffer state:
" Gold marks state. This is deliberately not mode-specific.
let s:modified = {
      \ 'airline_c': s:segment(s:colors.void, s:colors.gold, 'bold')
      \ }

for s:mode in [
      \ 'normal',
      \ 'insert',
      \ 'replace',
      \ 'visual',
      \ 'terminal',
      \ 'command',
      \ 'inactive',
      \ ]
  let g:airline#themes#starfield_void#palette[s:mode . '_modified'] =
        \ deepcopy(s:modified)
endfor

unlet s:mode

" Accents used by airline extensions.
" These are foreground accents only. They do not create new surfaces.
let g:airline#themes#starfield_void#palette.accents = {
      \ 'red':    [s:colors.crimson[0], '', s:colors.crimson[1], ''],
      \ 'green':  [s:colors.green[0],   '', s:colors.green[1],   ''],
      \ 'blue':   [s:colors.blue[0],    '', s:colors.blue[1],    ''],
      \ 'yellow': [s:colors.gold[0],    '', s:colors.gold[1],    ''],
      \ 'orange': [s:colors.orange[0],  '', s:colors.orange[1],  ''],
      \ 'purple': [s:colors.comment[0], '', s:colors.comment[1], ''],
      \ }

let &cpoptions = s:save_cpo
unlet s:save_cpo
