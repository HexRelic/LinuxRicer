"""The only door to root: a short list of files and commands, through pkexec.

Everything here needs *Allow changes outside my own folder* and your
password. The lists are checked again when a backup is undone, because
backup manifests are ordinary files in your home folder: editing one must not
be a way to get another file installed as root.

polkit asks for the password on every pkexec, so everything one target needs is
done by one call: a fixed script that gets what to do as arguments. It first
copies all new files to a folder that only root can write to and compares them
with the checksums in those arguments. So what is installed is what this
program meant when you typed the password, even if something changed the files
in between, and nothing is touched unless all of them are right.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from . import runner

FILES = tuple(re.compile(p) for p in (
    r"/boot/grub2?/themes/LinuxRicer/[A-Za-z0-9_]+\.(?:txt|png)",
    r"/etc/default/grub",
    r"/usr/share/plymouth/themes/linuxricer/[A-Za-z0-9_]+\.(?:plymouth|script|png)",
    r"/etc/lightdm/lightdm-gtk-greeter\.conf(?:\.d/99-linuxricer\.conf)?",
    r"/etc/lightdm/slick-greeter\.conf",
    r"/usr/share/themes/LinuxRicer-Login/(?:index\.theme|gtk-3\.0/gtk\.css)",
    r"/usr/share/backgrounds/linuxricer/greeter\.(?:png|jpg|jpeg|webp)",
    r"/usr/share/gnome-shell/extensions/linuxricer-login@localhost/(?:metadata\.json|extension\.js|stylesheet\.css)",
    r"/usr/share/gdm/dconf/95-linuxricer", r"/etc/dconf/db/gdm\.d/95-linuxricer", r"/etc/dconf/profile/gdm",
    r"/usr/share/sddm/themes/linuxricer/(?:Main\.qml|metadata\.desktop|theme\.conf|background\.png)",
    r"/etc/sddm\.conf\.d/zz-linuxricer\.conf", r"/etc/plasmalogin\.conf",
    r"/etc/greetd/regreet\.(?:toml|css)"))
COMMANDS = tuple(re.compile(p) for p in (
    r"update-grub", r"grub2?-mkconfig -o /boot/grub2?/grub\.cfg",
    r"plymouth-set-default-theme -R [A-Za-z0-9][A-Za-z0-9._-]*",
    r"/usr/share/gdm/generate-config", r"dconf update"))
# never $PATH: a program planted in ~/.local/bin must not run as root
SYSTEM_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"


def file_allowed(path: str) -> bool:
    return any(rx.fullmatch(path) for rx in FILES)


def is_privileged(argv: list[str]) -> bool:
    return bool(argv) and Path(argv[0]).name in ("pkexec", "sudo", "doas", "su", "run0")


def command_allowed(argv: list[str]) -> bool:
    """``argv`` starts with pkexec; the rest must be one of COMMANDS."""
    return (len(argv) > 1 and argv[0] == "pkexec" and not any(c.isspace() for a in argv for c in a)
            and any(rx.fullmatch(" ".join(argv[1:])) for rx in COMMANDS))


# "$@" is a list of steps: put DESTINATION SOURCE SHA256 | rm FILE | run N WORD... | try N WORD...
# A step that fails ends it, except a "try". One line for each step that worked.
SCRIPT = r"""
set -u; umask 022; PATH=/usr/sbin:/usr/bin:/sbin:/bin; export PATH; LC_ALL=C; export LC_ALL
d=$(mktemp -d /var/tmp/linuxricer.XXXXXXXX) || exit 9
clean() { i=0; while [ $i -lt $total ]; do rm -f -- "$d/$i"; i=$((i + 1)); done; rmdir -- "$d"; }
total=$#; trap clean EXIT
take() {
  n=0
  while [ $# -gt 0 ]; do
    case $1 in
      put) cat -- "$3" > "$d/$n" && printf '%s  %s\n' "$4" "$d/$n" | sha256sum -c --status || { echo "$2: not what LinuxRicer wrote" >&2; return 1; }; shift 4;;
      rm) shift 2;;
      run|try) shift $(($2 + 2));;
      *) return 1;;
    esac
    n=$((n + 1))
  done
}
call() {
  k=$1; shift
  case $k in 1) "$1";; 2) "$1" "$2";; 3) "$1" "$2" "$3";; 4) "$1" "$2" "$3" "$4";; *) return 1;; esac >&2
}
work() {
  n=0
  while [ $# -gt 0 ]; do
    case $1 in
      put) mkdir -p -- "$(dirname -- "$2")" && install -m 644 -T -- "$d/$n" "$2.lrnew" && mv -fT -- "$2.lrnew" "$2" || return 1; echo "ok $n"; shift 4;;
      rm) rm -f -- "$2" || return 1; rmdir -- "$(dirname -- "$2")" 2>/dev/null; echo "ok $n"; shift 2;;
      run|try) how=$1; k=$2; shift; if call "$@"; then echo "ok $n"; elif [ "$how" = run ]; then return 1; fi; shift $((k + 1));;
    esac
    n=$((n + 1))
  done
}
take "$@" && work "$@"
"""


@dataclass
class Step:
    kind: str  # put | rm | run | try
    path: str = ""
    data: bytes = b""
    argv: tuple[str, ...] = ()  # starts with pkexec, as in the plan


def put(path: str, data: bytes) -> Step:
    return Step("put", path, data)


def remove(path: str) -> Step:
    return Step("rm", path)


def command(argv: list[str], must: bool = True) -> Step:
    return Step("run" if must else "try", argv=tuple(argv))


def _refused(st: Step) -> str:
    if st.kind in ("run", "try"):
        return "" if command_allowed(list(st.argv)) else f"refused: {' '.join(st.argv)} is not on LinuxRicer's list of system commands"
    return "" if file_allowed(st.path) else f"refused: {st.path} is not on LinuxRicer's list of system files"


def _as_root(argv: list[str], timeout: float) -> runner.Result:
    pkexec, exe = (shutil.which(n, path=SYSTEM_PATH) for n in ("pkexec", argv[0]))
    if not pkexec or not exe:
        return runner.Result(False, 127, "", f"{'pkexec' if not pkexec else argv[0]}: not found")
    return runner.run([pkexec, exe, *argv[1:]], timeout=timeout)


def carry_out(steps: list[Step], staging: Path, timeout: float = 600) -> list[str]:
    """All steps with one password. For each step an empty string, or why it did not happen."""
    if not steps:
        return []
    bad = next((r for r in map(_refused, steps) if r), "")
    if bad:
        return [bad] * len(steps)
    src = staging / "system"
    src.mkdir(parents=True, exist_ok=True, mode=0o700)
    args: list[str] = []
    try:
        for i, st in enumerate(steps):
            if st.kind == "put":
                f = src / str(i)
                f.write_bytes(st.data)
                args += ["put", st.path, str(f), hashlib.sha256(st.data).hexdigest()]
            elif st.kind == "rm":
                args += ["rm", st.path]
            else:
                args += [st.kind, str(len(st.argv) - 1), *st.argv[1:]]
        res = _as_root(["sh", "-c", SCRIPT, "linuxricer", *args], timeout)
    finally:
        for i in range(len(steps)):
            (src / str(i)).unlink(missing_ok=True)
        src.rmdir()
    done = {int(n) for n in re.findall(r"^ok (\d+)$", res.out, re.M)}
    # 126 and 127 are pkexec's own: the password was not typed, or is not allowed
    why = "administrator authorisation failed or was cancelled" if res.code in (126, 127) and not done else ""
    why = why or (res.err or "").strip()[-200:] or "it failed"
    return ["" if i in done else why for i in range(len(steps))]
