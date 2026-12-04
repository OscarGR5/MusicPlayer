"""Scoped GTK styles for the MusicPlayer window."""

from pathlib import Path

from gi.repository import Gtk


class WindowTheme:
    def __init__(self, display):
        self._display = display
        self._stylesheet = Gtk.CssProvider()
        self._stylesheet.load_from_path(str(Path(__file__).with_name('assets') / 'musicplayer.css'))
        Gtk.StyleContext.add_provider_for_display(display, self._stylesheet, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def close(self):
        Gtk.StyleContext.remove_provider_for_display(self._display, self._stylesheet)
