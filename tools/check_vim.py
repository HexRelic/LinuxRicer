#!/usr/bin/env python3
"""Developer tool: load your real vimrc + plugins (read-only symlinks) in a temp HOME, apply the
LinuxRicer Vim target for a palette, and report which airline theme/colours are active.

Usage: python3 tools/check_vim.py [PALETTE]   (default: Dracula). Your own files are only read."""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL = os.path.expanduser("~")
H = tempfile.mkdtemp(prefix="lr-vim-")
os.makedirs(os.path.join(H, ".vim"))
for d in ("bundle", "plugged", "pack", "autoload"):
    src = os.path.join(REAL, ".vim", d)
    if os.path.isdir(src):
        if d == "autoload":
            shutil.copytree(src, os.path.join(H, ".vim", d), symlinks=True)
        else:
            os.symlink(src, os.path.join(H, ".vim", d))
shutil.copy(os.path.join(REAL, ".vimrc"), os.path.join(H, ".vimrc"))
pal = sys.argv[1] if len(sys.argv) > 1 else "Dracula"
env = dict(os.environ, HOME=H, GSETTINGS_BACKEND="memory")
env.pop("DBUS_SESSION_BUS_ADDRESS", None)
code = f"""
import sys; sys.path.insert(0, {ROOT!r})
from linuxricer.core.state import Rice
from linuxricer.core.schemes import by_name
from linuxricer.core import env as E, actions
from linuxricer import modules as M
r = Rice(); r.set_palette(by_name({pal!r}))
p = M.get('vim').build(r, E.detect()); p.actions = [a for a in p.actions if isinstance(a, actions.FileWrite)]
print(actions.Executor().apply([p], 't').ok)
"""
print(subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True).stdout.strip())
dump = os.path.join(H, "dump.vim")
open(dump, "w").write("""
function! LrDump() abort
  redir! > /tmp/lr-vim-out.txt
  silent! echo 'colors_name=' . get(g:, 'colors_name', '?')
  silent! echo 'airline_theme=' . get(g:, 'airline_theme', '?')
  silent! echo 'loaded_airline=' . exists('g:loaded_airline')
  silent! echo 'theme_file=' . string(globpath(&rtp, 'autoload/airline/themes/' . get(g:, 'airline_theme', 'x') . '.vim', 0, 1))
  silent! hi airline_a
  silent! hi Normal
  redir END
  qa!
endfunction
autocmd VimEnter * ++nested call timer_start(300, {-> LrDump()})
""")
subprocess.run(["timeout", "25", "script", "-qec", f"vim -N -c 'source {dump}'", "/dev/null"],
               env=dict(env, TERM="xterm-256color"), capture_output=True)
print(open("/tmp/lr-vim-out.txt").read() if os.path.exists("/tmp/lr-vim-out.txt") else "no output")
print("vimrc tail:\n" + "".join(open(os.path.join(H, ".vimrc")).readlines()[-12:]))
