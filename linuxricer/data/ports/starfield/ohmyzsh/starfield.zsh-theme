# ~/.oh-my-zsh/themes/starfield.zsh-theme
# Starfield Void theme for Oh My Zsh.
# NASA-punk flight manual aesthetic.
# Replace the entire active theme file with this content.

[[ -n ${ZSH_VERSION:-} ]] || return 0

# Prompt substitution is required for RPROMPT parameter expansion.
setopt PROMPT_SUBST PROMPT_PERCENT

# Provides EPOCHSECONDS when available.
zmodload zsh/datetime 2>/dev/null

# If a previous broken theme marked palette variables readonly in this shell,
# they cannot be reassigned here. Start a fresh shell with: exec zsh
if (( ${+SF_VOID_DARK} )) && [[ ${${(t)SF_VOID_DARK}:-} == *readonly* ]]; then
  print -u2 "starfield: SF_VOID_DARK is readonly in the current shell. Run: exec zsh"
  return 0
fi

# --- Color selection ---------------------------------------------------------
# Set STARFIELD_FORCE_TRUECOLOR=1 to force hex colors.
# Set STARFIELD_FORCE_256=1 to force 256-color approximations.

typeset -g __sf_colorterm=${COLORTERM:-}
__sf_colorterm=${__sf_colorterm:l}

typeset -g __sf_use_truecolor=0
if [[ ${STARFIELD_FORCE_256:-0} == 1 ]]; then
  __sf_use_truecolor=0
elif [[ ${STARFIELD_FORCE_TRUECOLOR:-0} == 1 || $__sf_colorterm == *truecolor* || $__sf_colorterm == *24bit* ]]; then
  __sf_use_truecolor=1
fi

if (( __sf_use_truecolor )); then
  typeset -g SF_VOID_DARK='#171B1F'
  typeset -g SF_VOID_MID='#3A4045'
  typeset -g SF_VOID_LIGHT='#AEB4BB'
  typeset -g SF_VOID_BRIGHT='#ECEAE5'

  typeset -g SF_NAVY_PRIMARY='#2E4E7E'
  typeset -g SF_NAVY_BRIGHT='#4A78A8'
  typeset -g SF_TELEMETRY_GREEN='#729E86'
  typeset -g SF_TELEMETRY_BRIGHT='#95C4A8'
  typeset -g SF_GOLD_PRIMARY='#D9B36A'
  typeset -g SF_GOLD_BRIGHT='#F0C75E'
  typeset -g SF_CRIMSON_PRIMARY='#A53838'
  typeset -g SF_CRIMSON_BRIGHT='#D05050'
  typeset -g SF_VOID_ORANGE='#F09A5E'
  typeset -g SF_VOID_EMBER='#E8722A'
  typeset -g SF_PURPLE_MIST='#7A5C7A'
  typeset -g SF_PURPLE_BRIGHT='#9C7E9C'
  typeset -g SF_CYAN_STEEL='#5B8C85'
  typeset -g SF_CYAN_BRIGHT='#7DB5AD'
else
  typeset -g SF_VOID_DARK='234'
  typeset -g SF_VOID_MID='238'
  typeset -g SF_VOID_LIGHT='249'
  typeset -g SF_VOID_BRIGHT='255'

  typeset -g SF_NAVY_PRIMARY='60'
  typeset -g SF_NAVY_BRIGHT='67'
  typeset -g SF_TELEMETRY_GREEN='108'
  typeset -g SF_TELEMETRY_BRIGHT='115'
  typeset -g SF_GOLD_PRIMARY='179'
  typeset -g SF_GOLD_BRIGHT='220'
  typeset -g SF_CRIMSON_PRIMARY='124'
  typeset -g SF_CRIMSON_BRIGHT='167'
  typeset -g SF_VOID_ORANGE='215'
  typeset -g SF_VOID_EMBER='208'
  typeset -g SF_PURPLE_MIST='96'
  typeset -g SF_PURPLE_BRIGHT='139'
  typeset -g SF_CYAN_STEEL='66'
  typeset -g SF_CYAN_BRIGHT='109'
fi

# --- Prompt construction helpers ---------------------------------------------
typeset -g __sf_segment_reply='' __sf_right_prompt=''
typeset -g __sf_git_reply='' __sf_python_reply='' __sf_node_reply='' __sf_rust_reply='' __sf_duration_reply=''
typeset -gA __sf_version_cache

__sf_segment_str() {
  local bg=$1 fg=$2 text=$3
  __sf_segment_reply=''
  [[ -n $text ]] || return 0

  # Escape percent signs so dynamic text cannot inject prompt escapes.
  text=${text//\%/%%}

  if [[ -n $bg && -n $fg ]]; then
    __sf_segment_reply="%F{$fg}%K{$bg}${text}%f%k "
  elif [[ -n $fg ]]; then
    __sf_segment_reply="%F{$fg}${text}%f "
  else
    __sf_segment_reply="${text} "
  fi
}

__sf_git_segment() {
  __sf_git_reply=''
  (( ${+commands[git]} )) || return 0

  local branch dirty='' status_output=''

  branch=$(GIT_OPTIONAL_LOCKS=0 git symbolic-ref --quiet --short HEAD 2>/dev/null) ||
    branch=$(GIT_OPTIONAL_LOCKS=0 git rev-parse --short HEAD 2>/dev/null) || return 0

  [[ -n $branch ]] || return 0

  status_output=$(GIT_OPTIONAL_LOCKS=0 git status --porcelain --untracked-files=no --ignore-submodules=dirty 2>/dev/null)
  [[ -n $status_output ]] && dirty='*'

  __sf_segment_str "$SF_NAVY_PRIMARY" "$SF_VOID_BRIGHT" " git:${branch}${dirty}"
  __sf_git_reply=$__sf_segment_reply
}

__sf_python_segment() {
  __sf_python_reply=''
  (( ${+commands[python3]} )) || return 0
  [[ -n ${VIRTUAL_ENV:-} || -f .venv/bin/activate ]] || return 0

  local py=${commands[python3]}
  if [[ -n ${VIRTUAL_ENV:-} && -x ${VIRTUAL_ENV}/bin/python ]]; then
    py=${VIRTUAL_ENV}/bin/python
  fi

  local key="python:${py}"
  if [[ -z ${__sf_version_cache[$key]+_} ]]; then
    local out
    out=$("$py" --version 2>&1)
    out=${out#Python }
    out=${out%% *}
    __sf_version_cache[$key]=$out
  fi

  if [[ -n ${__sf_version_cache[$key]} ]]; then
    __sf_segment_str "$SF_PURPLE_MIST" "$SF_CYAN_BRIGHT" " py:${__sf_version_cache[$key]}"
    __sf_python_reply=$__sf_segment_reply
  fi
}

__sf_node_segment() {
  __sf_node_reply=''
  (( ${+commands[node]} )) || return 0
  [[ -f package.json || -f package-lock.json || -f yarn.lock || -f pnpm-lock.yaml ]] || return 0

  local node_bin=${commands[node]}
  local key="node:${node_bin}"

  if [[ -z ${__sf_version_cache[$key]+_} ]]; then
    local out
    out=$("$node_bin" --version 2>/dev/null)
    __sf_version_cache[$key]=${out#v}
  fi

  if [[ -n ${__sf_version_cache[$key]} ]]; then
    __sf_segment_str "$SF_PURPLE_MIST" "$SF_VOID_BRIGHT" " node:${__sf_version_cache[$key]}"
    __sf_node_reply=$__sf_segment_reply
  fi
}

__sf_rust_segment() {
  __sf_rust_reply=''
  (( ${+commands[cargo]} )) || return 0
  [[ -f Cargo.toml || -f Cargo.lock ]] || return 0

  local cargo_bin=${commands[cargo]}
  local key="cargo:${cargo_bin}"

  if [[ -z ${__sf_version_cache[$key]+_} ]]; then
    local out
    out=$("$cargo_bin" --version 2>/dev/null)
    out=${out#cargo }
    out=${out%% *}
    __sf_version_cache[$key]=$out
  fi

  if [[ -n ${__sf_version_cache[$key]} ]]; then
    __sf_segment_str "$SF_PURPLE_MIST" "$SF_GOLD_BRIGHT" " cargo:${__sf_version_cache[$key]}"
    __sf_rust_reply=$__sf_segment_reply
  fi
}

__sf_duration_segment() {
  __sf_duration_reply=''
  local -i dur=${__sf_cmd_duration:-0}
  (( dur > 0 )) || return 0

  local label
  if (( dur >= 3600 )); then
    label=" $(( dur / 3600 ))h$(( (dur % 3600) / 60 ))m"
  elif (( dur >= 60 )); then
    label=" $(( dur / 60 ))m$(( dur % 60 ))s"
  else
    label=" ${dur}s"
  fi

  __sf_segment_str '' "$SF_VOID_ORANGE" "$label"
  __sf_duration_reply=$__sf_segment_reply
}

# --- Command timing and prompt refresh hooks ---------------------------------
typeset -g __sf_cmd_start='' __sf_cmd_duration=''

__sf_preexec_theme() {
  __sf_cmd_start=${EPOCHSECONDS:-$SECONDS}
}

__sf_precmd_theme() {
  if [[ -n $__sf_cmd_start ]]; then
    local now=${EPOCHSECONDS:-$SECONDS}
    __sf_cmd_duration=$(( now - __sf_cmd_start ))
    __sf_cmd_start=''
  else
    __sf_cmd_duration=''
  fi

  if [[ ${STARFIELD_DISABLE_GIT:-0} == 1 ]]; then
    __sf_git_reply=''
  else
    __sf_git_segment
  fi

  if [[ ${STARFIELD_DISABLE_LANGUAGES:-0} == 1 ]]; then
    __sf_python_reply=''
    __sf_node_reply=''
    __sf_rust_reply=''
  else
    __sf_python_segment
    __sf_node_segment
    __sf_rust_segment
  fi

  __sf_duration_segment

  __sf_right_prompt="${__sf_git_reply}${__sf_python_reply}${__sf_node_reply}${__sf_rust_reply}${__sf_duration_reply}"
}

typeset -ga precmd_functions preexec_functions
[[ -n ${precmd_functions[(r)__sf_precmd_theme]} ]] || precmd_functions+=(__sf_precmd_theme)
[[ -n ${preexec_functions[(r)__sf_preexec_theme]} ]] || preexec_functions+=(__sf_preexec_theme)

# --- Prompts -----------------------------------------------------------------
PROMPT="
%F{$SF_GOLD_PRIMARY}╭-%f
%F{$SF_VOID_BRIGHT}%K{$SF_NAVY_PRIMARY} %n %f%k %F{$SF_TELEMETRY_BRIGHT}%K{$SF_NAVY_PRIMARY} %m %f%k %F{$SF_VOID_BRIGHT}%K{$SF_VOID_MID} %~ %f%k
%F{$SF_GOLD_PRIMARY}╰-%f %(?.%F{$SF_TELEMETRY_GREEN}❯.%F{$SF_CRIMSON_BRIGHT}✗)%f "

RPROMPT='${__sf_right_prompt}'

PS2="%F{$SF_GOLD_PRIMARY}>%f "
PS3="%F{$SF_GOLD_PRIMARY}select>%f "
PS4="%F{$SF_VOID_MID}+%f "

# End of Starfield Void theme.
