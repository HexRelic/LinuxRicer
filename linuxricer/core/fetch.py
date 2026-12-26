"""Install the tmux plugin manager (TPM) and tmux-autoreload, pinned.

This is the only code in LinuxRicer that downloads other people's code, and
only when the user turns on "Install TPM and tmux-autoreload". Each plugin is
pinned to an exact commit:

  * with git: ``git clone`` then check that HEAD is the pinned commit (so TPM's
    own update key keeps working afterwards);
  * without git: the GitHub tarball of that commit, checked against a SHA-256
    before anything is unpacked.

Afterwards TPM's own ``bin/install_plugins`` runs, which finds both plugins
already in place and initialises them.

Runs as a script (stdlib only) so it works the same from a checkout, the .deb
or the Arch package:  python3 fetch.py tmux-plugins ~/.tmux/plugins
"""

from __future__ import annotations

import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

PLUGINS = {
    # name: (repository, pinned commit, sha256 of the GitHub tarball of that commit or tag)
    "tpm": ("tmux-plugins/tpm", "7bdb7ca33c9cc6440a600202b50142f401b6fe21",
            "v3.1.0", "2411fc416c4475d297f61078d0a03afb3a1f5322fff26a13fdb4f20d7e975570"),
    "tmux-autoreload": ("b0o/tmux-autoreload", "e98aa3b74cfd5f2df2be2b5d4aa4ddcc843b2eba",
                        "e98aa3b74cfd5f2df2be2b5d4aa4ddcc843b2eba",
                        "978bd0de55fd066d17f9086364ad4fd5e9abd2cc77ddc37a34a0859db82e7bce"),
}


def _git(dest: Path, repo: str, commit: str, ref: str) -> None:
    tmp = Path(tempfile.mkdtemp(prefix=f".{dest.name}-", dir=dest.parent))
    try:
        argv = ["git", "-c", "advice.detachedHead=false", "clone", "-q"]
        argv += ["--depth", "1", "--branch", ref] if ref != commit else []
        subprocess.run(argv + [f"https://github.com/{repo}", str(tmp / "r")], check=True, timeout=180)
        if ref == commit:
            subprocess.run(["git", "-C", str(tmp / "r"), "-c", "advice.detachedHead=false", "checkout", "-q", commit],
                           check=True, timeout=60)
        head = subprocess.run(["git", "-C", str(tmp / "r"), "rev-parse", "HEAD"], check=True, timeout=30,
                              capture_output=True, text=True).stdout.strip()
        if head != commit:
            raise RuntimeError(f"{repo}: got commit {head}, expected {commit}")
        (tmp / "r").rename(dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _tarball(dest: Path, repo: str, ref: str, sha: str) -> None:
    url = f"https://codeload.github.com/{repo}/tar.gz/{ref}"
    with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 - fixed https URL
        data = r.read(20 * 1024 * 1024)
    got = hashlib.sha256(data).hexdigest()
    if got != sha:
        raise RuntimeError(f"{repo}: download does not match the pinned checksum ({got})")
    tmp = Path(tempfile.mkdtemp(prefix=f".{dest.name}-", dir=dest.parent))
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            if hasattr(tarfile, "data_filter"):
                tf.extractall(tmp, filter="data")
            else:  # Python < 3.11.4: refuse anything that is not a plain file or folder inside tmp
                for m in tf.getmembers():
                    if not (m.isfile() or m.isdir()) or m.name.startswith("/") or ".." in Path(m.name).parts:
                        raise RuntimeError(f"{repo}: unexpected entry {m.name!r} in the download")
                tf.extractall(tmp)
        (top,) = [p for p in tmp.iterdir() if p.is_dir()]
        top.rename(dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def install_tmux_plugins(base: Path) -> int:
    base.mkdir(parents=True, exist_ok=True)  # mkdir -p ~/.tmux/plugins
    for name, (repo, commit, ref, sha) in PLUGINS.items():
        dest = base / name
        if dest.is_dir() and any(dest.iterdir()):
            print(f"{name}: already installed")
            continue
        if dest.exists():
            dest.rmdir()
        if shutil.which("git"):
            _git(dest, repo, commit, ref)
        else:
            _tarball(dest, repo, ref, sha)
        print(f"{name}: installed ({commit[:12]})")
    tpm = base / "tpm/bin/install_plugins"
    res = subprocess.run(["bash", str(tpm)], timeout=300, capture_output=True, text=True)
    print(res.stdout.strip())
    if res.returncode != 0:
        print(res.stderr.strip() or res.stdout.strip(), file=sys.stderr)
    return res.returncode


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] != "tmux-plugins":
        print("usage: fetch.py tmux-plugins DIR", file=sys.stderr)
        return 2
    try:
        return install_tmux_plugins(Path(os.path.expanduser(argv[2])))
    except Exception as e:  # noqa: BLE001 - reported back to the app as a warning
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
