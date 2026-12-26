// SPDX-License-Identifier: GPL-3.0-or-later
// Where the windows are, so that snow lies on them and sparks bounce. X11 says it itself; Sway
// and Hyprland are asked over their local socket. Other Wayland compositors keep it to
// themselves: there the list is empty, and snow only lies on the ground.

import gi from 'gi';
import Gdk from 'gi://Gdk?version=3.0';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

const MOST = 100;
/** The title of our own window. */
export const SELF = 'LinuxRicer sky';

/** Gives done() one {rects, fullscreen} per place: rects from the lowest to the highest, relative to it. */
export function windowsOf(places, done) {
    const sway = GLib.getenv('SWAYSOCK'), hypr = GLib.getenv('HYPRLAND_INSTANCE_SIGNATURE');
    const answer = list => done(places.map(p => local(list, p)));
    if (!GLib.getenv('WAYLAND_DISPLAY') || GLib.getenv('GDK_BACKEND') === 'x11')
        answer(onX11());
    else if (sway)
        ask(sway, swayMessage(4), reply => answer(fromSway(reply)));
    else if (hypr)
        ask(`${GLib.get_user_runtime_dir()}/hypr/${hypr}/.socket.sock`, new TextEncoder().encode('[[BATCH]]j/monitors;j/clients'), reply => answer(fromHyprland(reply)));
    else
        answer([]);
}

/** What of it is on this place, and whether a fullscreen window covers it. */
export function local(list, p) {
    const rects = [];
    let fullscreen = false;
    for (const r of list.slice(-MOST)) {
        if (r.x + r.w <= p.x || r.x >= p.x + p.width || r.y + r.h <= p.y || r.y >= p.y + p.height)
            continue;
        const covers = !r.dock && r.x <= p.x && r.y <= p.y && r.x + r.w >= p.x + p.width && r.y + r.h >= p.y + p.height;
        fullscreen = covers && r.full !== false;
        rects.push({id: r.id, x: r.x - p.x, y: r.y - p.y, w: r.w, h: r.h, dock: !!r.dock});
    }
    return {rects, fullscreen};
}

// ------------------------------------------------------------------- X11
let Wnck = null;
if (!GLib.getenv('WAYLAND_DISPLAY') || GLib.getenv('GDK_BACKEND') === 'x11') {
    try {
        Wnck = gi.require('Wnck', '3.0');
    } catch {
        // then without it, see below
    }
}

function onX11() {
    if (!Wnck)
        return plain();
    const W = Wnck.WindowType, screen = Wnck.Screen.get_default();
    screen.force_update();
    const now = screen.get_active_workspace(), out = [];
    for (const w of screen.get_windows_stacked()) {
        if (w.get_name() === SELF)
            continue;       // the glass in front of everything is not something to land on
        const type = w.get_window_type(), dock = type === W.DOCK;
        if (![W.NORMAL, W.DIALOG, W.UTILITY, W.TOOLBAR, W.DOCK].includes(type) || w.is_minimized() || now && !w.is_visible_on_workspace(now))
            continue;
        const [x, y, width, height] = w.get_geometry();
        out.push({id: w.get_xid(), x, y, w: width, h: height, dock, full: w.is_fullscreen()});
    }
    return out;
}

/**
 * Without libwnck. A window that draws its title bar itself has its shadow as a part of it, and
 * how wide that is can't be read here: rather no snow on it than snow in the air above it.
 */
function plain() {
    const T = Gdk.WindowTypeHint, solid = new Set([T.NORMAL, T.DIALOG, T.UTILITY, T.TOOLBAR, T.DOCK]), out = [];
    for (const win of Gdk.Screen.get_default().get_window_stack() ?? []) {
        const hint = win.get_type_hint(), dock = hint === T.DOCK;
        if (!solid.has(hint) || !win.is_visible())
            continue;
        const f = win.get_frame_extents(), [, x, y] = win.get_origin(), p = Gdk.Display.get_default().get_monitor_at_window(win).get_geometry();
        const full = f.x === p.x && f.y === p.y && f.width === p.width && f.height === p.height;
        if (dock || full || f.x !== x || f.y !== y)
            out.push({id: win.get_xid?.() ?? out.length, x: f.x, y: f.y, w: f.width, h: f.height, dock, full});
    }
    return out;
}

// ------------------------------------------------------------ Sway, Hyprland
/** One question over a local socket. No answer is an empty one. (Callbacks: see main.js on promises.) */
function ask(path, bytes, done) {
    const cancel = new Gio.Cancellable();
    const stop = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 400, () => {
        cancel.cancel();
        return GLib.SOURCE_REMOVE;
    });
    let con = null, size = 0, want = Infinity;
    const parts = [];
    const finish = () => {
        if (!cancel.is_cancelled())
            GLib.source_remove(stop);
        try {
            con?.close(null);
        } catch {
            // it is gone already
        }
        const all = new Uint8Array(size);
        parts.reduce((at, p) => (all.set(p, at), at + p.length), 0);
        done(all);
    };
    const read = left => {
        if (left === 0 || size >= want) {
            finish();
            return;
        }
        con.get_input_stream().read_bytes_async(65536, GLib.PRIORITY_DEFAULT, cancel, (stream, res) => {
            let part = [];
            try {
                part = stream.read_bytes_finish(res).toArray();
            } catch {
                // too late, or gone
            }
            if (part.length === 0) {
                finish();
                return;
            }
            parts.push(part);
            size += part.length;
            // Sway keeps the line open: its header says how much there is to read
            if (parts.length === 1 && part.length >= 14 && new TextDecoder().decode(part.subarray(0, 6)) === 'i3-ipc')
                want = 14 + new DataView(part.buffer, part.byteOffset).getUint32(6, true);
            read(left - 1);
        });
    };
    new Gio.SocketClient().connect_async(Gio.UnixSocketAddress.new(path), cancel, (client, res) => {
        try {
            con = client.connect_finish(res);
            con.get_output_stream().write_all(bytes, cancel);
        } catch {
            finish();
            return;
        }
        read(400);
    });
}

function swayMessage(type) {
    const m = new Uint8Array(14);
    m.set(new TextEncoder().encode('i3-ipc'));
    new DataView(m.buffer).setUint32(10, type, true);
    return m;
}

export function fromSway(reply) {
    let tree;
    try {
        tree = JSON.parse(new TextDecoder().decode(reply.subarray(14)));
    } catch {
        return [];
    }
    const out = [];
    let left = 5000;
    const walk = (n, floating) => {
        if (left-- < 0)
            return;
        if (n.pid && n.visible !== false && !(n.nodes?.length)) {
            // the title bar is not a part of the window, but snow lies on it
            const top = Math.max(0, n.deco_rect?.height ?? 0);
            out.push({id: n.id, x: n.rect.x, y: n.rect.y - top, w: n.rect.width, h: n.rect.height + top, full: n.fullscreen_mode > 0, floating});
        }
        for (const c of n.nodes ?? [])
            walk(c, floating);
        for (const c of n.floating_nodes ?? [])
            walk(c, true);
    };
    walk(tree, false);
    return out.sort((a, b) => a.floating - b.floating);
}

export function fromHyprland(reply) {
    // two JSON lists, one after the other
    const text = new TextDecoder().decode(reply), cut = text.search(/\]\s*\[/);
    try {
        const monitors = JSON.parse(text.slice(0, cut + 1)), clients = JSON.parse(text.slice(cut + 1));
        const shown = new Set(monitors.flatMap(m => [m.activeWorkspace?.id, m.specialWorkspace?.id]).filter(Boolean));
        return clients.filter(c => c.mapped && !c.hidden && shown.has(c.workspace?.id))
            .sort((a, b) => a.floating - b.floating || b.focusHistoryID - a.focusHistoryID)
            .map(c => ({id: c.address, x: c.at[0], y: c.at[1], w: c.size[0], h: c.size[1], full: !!c.fullscreen}));
    } catch {
        return [];
    }
}
