// gjs -m window.js TITLE WIDTH HEIGHT : a plain window for the snow to land on.
import Gtk from 'gi://Gtk?version=4.0';
import GLib from 'gi://GLib';

const [title, w, h] = ARGV;
Gtk.init();
const win = new Gtk.Window({title, default_width: Number(w), default_height: Number(h)});
win.set_child(new Gtk.Label({label: title}));
win.present();
new GLib.MainLoop(null, false).run();
