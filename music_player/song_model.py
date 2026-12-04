"""GTK song objects, search matching, and thumbnail reuse for recycled rows."""

from datetime import datetime
from functools import lru_cache

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, GObject, Gtk  # noqa: E402


class SongItem(GObject.Object):
    playing = GObject.Property(type=bool, default=False)

    def __init__(self, song):
        super().__init__()
        self.song = song
        self.search_text = " ".join((song.title, song.artist, song.album)).casefold()

    def matches(self, query):
        return all(term in self.search_text for term in query.casefold().split())


def compare_songs(first, second, field):
    a, b = getattr(first.song, field), getattr(second.song, field)
    if field == "date_added_ns":
        a, b = (a, first.song.id), (b, second.song.id)
    elif isinstance(a, str):
        a, b = a.casefold(), b.casefold()
    return (a > b) - (a < b)


def format_date_added(timestamp):
    return datetime.fromtimestamp(timestamp // 1_000_000_000).date().isoformat()


def format_duration(seconds):
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"


@lru_cache(maxsize=256)
def _cached_texture(path):
    return Gdk.Texture.new_from_filename(path)


def thumbnail_texture(path):
    try:
        # Failed reads are not cached: a scan can regenerate an evicted thumbnail.
        return _cached_texture(path) if path else None
    except (GLib.Error, OSError):
        return None


class ArtworkImage(Gtk.Image):
    """Fixed-size thumbnail with a rounded GTK clip and a symbolic fallback."""

    def __init__(self, size):
        super().__init__(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER,
                         overflow=Gtk.Overflow.HIDDEN, css_classes=['mp-artwork'])
        self._size = size
        self.set_size_request(size, size)
        self.set_texture(None)

    def set_texture(self, texture):
        if texture is None:
            self.set_pixel_size(min(20, self._size // 2))
            self.set_from_icon_name('audio-x-generic-symbolic')
        else:
            self.set_pixel_size(self._size)
            self.set_from_paintable(texture)
