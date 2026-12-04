"""Artwork palette and GTK integration tests using synthetic, cached covers."""

from colorsys import hls_to_rgb
from dataclasses import replace

import gi
import pytest

gi.require_version('Gdk', '4.0')
gi.require_version('Gtk', '4.0')
from gi.repository import Gdk, Gtk

from music_player.artwork import GdkPixbuf, cache_artwork
from music_player.song_model import thumbnail_texture
from music_player.theme import DEFAULT_PALETTE, _extract_palette, palette_for_artwork
from test_audio import wait_for
from test_library_ui import open_window


def make_cover(directory, color, *, background=None):
    pixbuf = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, 96, 96)
    pixbuf.fill(color if background is None else background)
    if background is not None:
        pixbuf.new_subpixbuf(28, 28, 40, 40).fill(color)
    _, png = pixbuf.save_to_bufferv('png', [], [])
    return cache_artwork(bytes(png), directory)


def contrast(first, second):
    def luminance(color):
        channels = (int(color[index:index + 2], 16) / 255 for index in (1, 3, 5))
        linear = (value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
                  for value in channels)
        return sum(weight * channel for weight, channel in zip((0.2126, 0.7152, 0.0722), linear))

    dark, light = sorted((luminance(first), luminance(second)))
    return (light + 0.05) / (dark + 0.05)


@pytest.mark.parametrize('background', [0x000000FF, 0xFFFFFFFF, 0xD000FC18])
def test_palette_ignores_black_white_and_transparent_borders(tmp_path, background):
    solid = make_cover(tmp_path, 0xD36527FF)
    bordered = make_cover(tmp_path, 0xD36527FF, background=background)
    expected = palette_for_artwork(solid)
    assert expected != DEFAULT_PALETTE
    assert palette_for_artwork(bordered) == expected
    _extract_palette.cache_clear()
    assert palette_for_artwork(bordered) == expected


def test_missing_invalid_or_unsuitable_artwork(tmp_path):
    invalid = tmp_path / 'invalid.png'
    invalid.write_bytes(b'Not a thumbnail')
    for path in (None, invalid, tmp_path / 'missing.png'):
        assert palette_for_artwork(path) == DEFAULT_PALETTE
    for color in (0x000000FF, 0xFFFFFFFF, 0x999999FF, 0xFF000020, 0x100008FF, 0xFFF9EFFF):
        assert palette_for_artwork(make_cover(tmp_path, color)) == DEFAULT_PALETTE


def test_palette_is_cached_by_artwork_identity(tmp_path):
    path = make_cover(tmp_path, 0xD71375FF)
    _extract_palette.cache_clear()
    first = palette_for_artwork(path)
    assert palette_for_artwork(path) is first
    assert _extract_palette.cache_info().misses == 1
    assert _extract_palette.cache_info().hits == 1
    assert _extract_palette.cache_info().maxsize == 256


def test_palette_contrast_across_hues(tmp_path):
    palettes = [DEFAULT_PALETTE]
    for index in range(36):
        rgb = hls_to_rgb(index / 36, 0.5, 1)
        color = int(''.join(f'{round(channel * 255):02x}' for channel in rgb) + 'ff', 16)
        palettes.append(palette_for_artwork(make_cover(tmp_path, color)))
    assert all(palette != DEFAULT_PALETTE for palette in palettes[1:])

    for palette in palettes:
        assert contrast(palette.accent, palette.on_accent) >= 4.5
        assert contrast(palette.accent, palette.player) >= 4.5
        assert contrast(palette.accent, palette.selection) >= 4.5
        assert contrast(palette.accent, palette.tonal) >= 4.5
        assert contrast('#e5e7eb', palette.tonal) >= 4.5
        for surface in (palette.player, palette.selection, '#141619', '#1c1f25', '#272c34'):
            assert contrast('#a6adbb', surface) >= 4.5
        assert contrast('#8590a1', palette.player) >= 3


def playing_marker(widget):
    if widget.get_mapped() and widget.has_css_class('mp-playing'):
        return widget
    child = widget.get_first_child()
    while child is not None:
        marker = playing_marker(child)
        if marker is not None:
            return marker
        child = child.get_next_sibling()
    return None


@pytest.mark.skipif(not Gtk.init_check(), reason='No graphical display available')
def test_track_event_owns_palette_and_artwork(tmp_path, indexed_songs, monkeypatch):
    first_cover = make_cover(tmp_path, 0xE16E24FF)
    second_cover = make_cover(tmp_path, 0x1239DAFF)
    songs = [replace(song, artwork_path=artwork) for song, artwork in
             zip(indexed_songs, (first_cover, second_cover, first_cover, None))]
    with open_window() as window:
        wait_for(lambda: not window.scanner.running)
        theme = window._theme
        changes = []
        apply = theme.set_artwork

        def record(path):
            changes.append(path)
            apply(path)

        monkeypatch.setattr(theme, 'set_artwork', record)
        window.controller.activate(songs, 0)
        wait_for(lambda: window.controller.state == 'playing' and playing_marker(window.view) is not None)
        assert theme.palette == palette_for_artwork(first_cover)
        expected = Gdk.RGBA()
        assert expected.parse(theme.palette.accent)
        assert playing_marker(window.view).get_color().equal(expected)
        window.controller.play_pause()
        wait_for(lambda: window.controller.state == 'paused')
        for index in range(window.sorted.get_n_items()):
            if window.sorted.get_item(index).song.id == songs[1].id:
                window.selection.select_item(index, True)
                break
        window._tick()
        window.controller.set_volume(0.5)
        window.controller.seek(0.2)
        wait_for(lambda: not window.player.seeking)
        window.bar.update_progress()
        assert changes == [first_cover]
        assert window.bar.cover.get_paintable() == thumbnail_texture(first_cover)

        for index in (1, 2, 1, 3, 0, 2):
            window.controller.activate(songs, index, playing=False)
        wait_for(lambda: window.controller.state == 'paused')
        assert changes == [first_cover, second_cover, first_cover, second_cover, None, first_cover, first_cover]
        assert window.controller.current.id == songs[2].id
        assert theme.palette == palette_for_artwork(first_cover)
        assert window.bar.cover.get_paintable() == thumbnail_texture(first_cover)
        assert window.bar.cover is window.bar._cover_stack.get_visible_child()
        wait_for(lambda: not window.bar._cover_stack.get_transition_running())
        window.controller.activate(songs, 3, playing=False)
        assert theme.palette == DEFAULT_PALETTE
        assert window.bar.cover.get_paintable() is None


@pytest.mark.skipif(not Gtk.init_check(), reason='No graphical display available')
def test_play_shape_and_stacks_with_animations_disabled(tmp_path, indexed_songs):
    artwork = make_cover(tmp_path, 0x20BE6AFF)
    song = replace(indexed_songs[0], artwork_path=artwork)
    settings = Gtk.Settings.get_default()
    original = settings.get_property('gtk-enable-animations')
    settings.set_property('gtk-enable-animations', False)
    try:
        with open_window((720, 400)) as window:
            wait_for(lambda: not window.scanner.running)
            window.controller.activate([song])
            wait_for(lambda: window.controller.state == 'playing')
            bar = window.bar
            assert bar.play.has_css_class('mp-playing-shape')
            assert bar.play.get_tooltip_text() == 'Pause (Space)'
            assert not bar._cover_stack.get_transition_running()
            assert bar.cover.get_paintable() == thumbnail_texture(artwork)
            assert not window._heading.get_layout().is_ellipsized()
            window.sidebar.select_row(window._statistics_row)
            assert not window._content_stack.get_transition_running()
            assert window._content_stack.get_visible_child() is window.statistics
            bar.play.emit('clicked')
            wait_for(lambda: window.controller.state == 'paused')
            assert not bar.play.has_css_class('mp-playing-shape')
            assert bar.play.get_tooltip_text() == 'Play (Space)'
    finally:
        settings.set_property('gtk-enable-animations', original)
