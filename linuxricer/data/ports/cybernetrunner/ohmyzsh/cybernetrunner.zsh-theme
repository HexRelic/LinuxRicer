# CyberNetrunner Oh My Zsh theme v3.2.0
# Visual prompt only. No network access, no background processes, no shell hooks.

ZSH_THEME_GIT_PROMPT_PREFIX='%{$fg_bold[cyan]%}git:%{$reset_color%}'
ZSH_THEME_GIT_PROMPT_SUFFIX='%{$fg[red]%} //%{$reset_color%}'
ZSH_THEME_GIT_PROMPT_DIRTY='%{$fg_bold[yellow]%}*%{$reset_color%}'
ZSH_THEME_GIT_PROMPT_CLEAN='%{$fg_bold[cyan]%}+%{$reset_color%}'
ZSH_THEME_GIT_PROMPT_ADDED='%{$fg_bold[cyan]%}+%{$reset_color%}'
ZSH_THEME_GIT_PROMPT_MODIFIED='%{$fg_bold[yellow]%}~%{$reset_color%}'
ZSH_THEME_GIT_PROMPT_DELETED='%{$fg_bold[red]%}-%{$reset_color%}'
ZSH_THEME_GIT_PROMPT_RENAMED='%{$fg_bold[cyan]%}>%{$reset_color%}'
ZSH_THEME_GIT_PROMPT_UNMERGED='%{$fg_bold[red]%}!%{$reset_color%}'
ZSH_THEME_GIT_PROMPT_UNTRACKED='%{$fg_bold[red]%}?%{$reset_color%}'

setopt prompt_subst

PROMPT='%{$fg_bold[red]%}//%{$reset_color%} %{$fg_bold[cyan]%}%n%{$fg[white]%}@%m%{$reset_color%} %{$fg[blue]%}%~%{$reset_color%} $(git_prompt_info)
%{$fg_bold[red]%}└─%{$fg_bold[cyan]%}❯%{$reset_color%} '
RPROMPT='%(?.%{$fg_bold[cyan]%}READY%{$reset_color%}.%{$fg_bold[red]%}ERR:%?%{$reset_color%}) %{$fg[yellow]%}%D{%H:%M}%{$reset_color%}'
