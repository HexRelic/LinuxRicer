"""Nothing in a window may move because the pointer passes by, a button is pressed or another window comes to the front."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import _isolated  # noqa: F401 - first: nothing of this may reach the real desktop

from linuxricer import modules as M
from linuxricer.core import env as E
from linuxricer.core.state import DRAWN, Rice, shipped_rices
from linuxricer.core.steady import steady
from test_ui import _xvfb

HERE = Path(__file__).parent


def one_line(css: str) -> str:
    return " ".join(css.split())


class TestSteady(unittest.TestCase):
    def test_sizes_come_from_the_widget_at_rest(self):
        for css, want in {
            "toolbar, toolbar:backdrop { padding: 2px; color: red; }": "toolbar { padding: 2px; color: red; } toolbar:backdrop { color: red; }",
            "tab:checked { font-weight: bold; border-bottom: 2px solid @t_line; }": "tab:checked { border-bottom-color: @t_line; }",
            "entry:focus { border: 0; min-height: 3px; }": "entry:focus { border-color: transparent; }",
            "row:hover { margin: 2px; }": "",
            # nothing to do
            "button { padding: 2px; }": "button { padding: 2px; }",
            "button:hover { color: red; }": "button:hover { color: red; }",
            "iconview:selected, .view:selected:focus { border: 2px solid red; }": "iconview:selected, .view:selected:focus { border: 2px solid red; }",
        }.items():
            with self.subTest(css):
                self.assertEqual(one_line(steady(css)), want)

    def test_what_is_not_a_rule_stays(self):
        top = "/* a: hover { padding } */ @define-color x #fff;"
        spin = "@keyframes spin { from { padding: 1px; } to { padding: 2px; } }"
        body = '/* padding: 1px; */ background: url("a;b{}.png"); padding: 3px;'
        self.assertEqual(one_line(steady(f"{top}\nb:not(.x, .y):active, c {{ {body} }}\n{spin}")),
                         f'{top} c {{ {body} }} b:not(.x, .y):active {{ background: url("a;b{{}}.png"); }} {spin}')

    def test_no_sheet_of_any_rice_moves_a_widget(self):
        """For GTK 3 and 4, whole themes and the colours for a theme of your own."""
        looks = {r["style"]["flavor"]: r for r in shipped_rices()}
        sheets = 0
        for flavor, r in looks.items():
            for target, options in [("gtk_colors", {}), *(("gtk_theme", {"template": t}) for t in ("cybernetrunner", "wildstyle", "starfield"))]:
                rice = Rice()
                rice.load_dict(r, trusted=True)
                rice.module_opts(target).update(options)
                for a in M.get(target).build(rice, E.get()).actions:
                    if not str(getattr(a, "path", "")).endswith("gtk.css"):
                        continue
                    css = a.content(None) if callable(a.content) else a.content
                    sheets += 1
                    with self.subTest(f"{flavor}, {target} {options}, {a.path.parent.name}"):
                        self.assertTrue(steady(css) == css, "has a size that depends on a state")
        self.assertGreater(sheets, 11 * len(DRAWN))

    def test_nothing_moves_in_the_real_gtk_3(self):
        got = _xvfb()
        if got is None:
            self.skipTest("Xvfb not installed")
        server, display = got
        rices, looks = {r["name"]: r for r in shipped_rices()}, {}
        for r in rices.values():
            looks.setdefault(r["style"]["flavor"], r)
        with tempfile.TemporaryDirectory() as data:
            def make(name: str, r: dict, **opts: str) -> None:
                rice = Rice()
                rice.load_dict(r, trusted=True)
                rice.module_opts("gtk_theme").update(opts)
                d = Path(data, "themes", name, "gtk-3.0")
                d.mkdir(parents=True)
                d.joinpath("gtk.css").write_text(next(a.content for a in M.get("gtk_theme").build(rice, E.get()).actions
                                                      if str(getattr(a, "path", "")).endswith("gtk-3.0/gtk.css")))
            for look in DRAWN:
                make(look, looks[look])
            for template in ("cybernetrunner", "wildstyle", "starfield"):
                make(f"plain-{template}", rices["Nordic Calm"], template=template)
                make(f"fumetti-{template}", rices["Fumetti"], template=template)
            try:
                env = {**os.environ, "DISPLAY": display, "GDK_BACKEND": "x11", "NO_AT_BRIDGE": "1", "XDG_DATA_HOME": data, "LR_KEEP_DISPLAY": "1"}
                res = subprocess.run([sys.executable, str(HERE / "_steady3.py")], env=env, capture_output=True, text=True, timeout=120)
            finally:
                server.terminate()
                server.wait()
        self.assertTrue(res.stdout.strip(), res.stderr[-2000:])
        out = json.loads(res.stdout)
        self.assertEqual(len(out), len(DRAWN) + 6)
        for theme, moved in out.items():
            with self.subTest(theme):
                self.assertEqual(moved, {})


if __name__ == "__main__":
    unittest.main()
