"""Scoped GTK styles and track-artwork palettes for the MusicPlayer window."""

from colorsys import hls_to_rgb, rgb_to_hls
from dataclasses import dataclass, fields
from functools import lru_cache
from pathlib import Path

from gi.repository import Gtk

from .artwork import GdkPixbuf, GLib, THUMBNAIL_SIZE


@dataclass(frozen=True)
class Palette:
    accent: str
    on_accent: str
    player: str
    tonal: str
    selection: str

    def css(self):
        return '\n'.join(f'@define-color mp_{field.name} {getattr(self, field.name)};' for field in fields(self))


DEFAULT_PALETTE = Palette('#b7d3fa', '#141619', '#252e3c', '#354355', '#303e51')


def _hls_color(hue, lightness, saturation):
    return '#' + ''.join(f'{round(channel * 255):02x}' for channel in hls_to_rgb(hue, lightness, saturation))


@lru_cache(maxsize=256)
def _extract_palette(artwork_path):
    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(artwork_path, THUMBNAIL_SIZE, THUMBNAIL_SIZE, True)
    pixels = pixbuf.get_pixels()
    width, height = pixbuf.get_width(), pixbuf.get_height()
    stride, channels = pixbuf.get_rowstride(), pixbuf.get_n_channels()

    # Each spaced sample contributes to its two nearest hue bins. This keeps
    # covers with a color gradient or hues near red's wraparound in one family.
    bins = 18
    weights = [0.0] * bins
    chromatic, sampled = 0, 0
    for y in range(0, height, 4):
        for x in range(0, width, 4):
            sampled += 1
            offset = y * stride + x * channels
            alpha = pixels[offset + 3] / 255 if channels == 4 else 1.0
            if alpha < 0.5:
                continue
            red, green, blue = pixels[offset:offset + 3]
            hue, lightness, saturation = rgb_to_hls(red / 255, green / 255, blue / 255)
            if not (0.12 <= lightness <= 0.88) or saturation < 0.20:
                continue
            chromatic += 1
            position = hue * bins
            bucket = int(position)
            fraction = position - bucket
            weight = alpha * saturation * (1 - abs(2 * lightness - 1))
            weights[bucket % bins] += weight * (1 - fraction)
            weights[(bucket + 1) % bins] += weight * fraction

    if chromatic < sampled * 0.03:
        return DEFAULT_PALETTE

    hue = max(range(bins), key=weights.__getitem__) / bins
    # Keep accent luminance high and the surface tones dark across all hues.
    return Palette(
        accent=_hls_color(hue, 0.80, 0.68),
        on_accent=DEFAULT_PALETTE.on_accent,
        player=_hls_color(hue, 0.17, 0.30),
        tonal=_hls_color(hue, 0.25, 0.27),
        selection=_hls_color(hue, 0.225, 0.30),
    )


def palette_for_artwork(artwork_path):
    if artwork_path:
        try:
            return _extract_palette(str(artwork_path))
        except (GLib.Error, OSError):
            # A rescan can restore missing or corrupt cached thumbnails.
            pass
    return DEFAULT_PALETTE


class WindowTheme:
    def __init__(self, display):
        self._display = display
        self._stylesheet = Gtk.CssProvider()
        self._stylesheet.load_from_path(str(Path(__file__).with_name('assets') / 'musicplayer.css'))
        Gtk.StyleContext.add_provider_for_display(display, self._stylesheet, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self._colors = Gtk.CssProvider()
        self.palette = DEFAULT_PALETTE
        self._colors.load_from_data(self.palette.css().encode())
        Gtk.StyleContext.add_provider_for_display(display, self._colors, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)

    def set_artwork(self, artwork_path):
        palette = palette_for_artwork(artwork_path)
        if palette != self.palette:
            self.palette = palette
            self._colors.load_from_data(palette.css().encode())

    def close(self):
        Gtk.StyleContext.remove_provider_for_display(self._display, self._colors)
        Gtk.StyleContext.remove_provider_for_display(self._display, self._stylesheet)
