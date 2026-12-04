# MusicPlayer v0.8.0

## What's new

- **Date Added** is sortable, and All Songs starts with the newest additions.
  New songs use their first import date. Existing entries use the file creation
  time when available, with modification time as a fallback. Hover over a date to see whether it is estimated.
- **Play** and **Shuffle** appear side by side in All Songs and playlists.
  Play follows the library's selected sort order or the playlist's saved order.
  Shuffle picks a random playable first track and shuffles the queue from the
  start. Both buttons play the whole collection while a search is active.
- **Shuffle, repeat, volume, and mute** carry over when you reopen MusicPlayer.
  Any volume level saved in v0.7.0 is retained.

## Install or update

Follow the [Fedora installation and update instructions](https://github.com/OscarGR5/MusicPlayer/blob/v0.8.0/README.md#fedora-installation-and-launch).
On the first launch, MusicPlayer upgrades the existing library database and
fills in estimated dates during its background scan. Playlists and listening
history carry over.

The release runs from a source checkout with GTK4 and GStreamer on Fedora.
See the [changelog](https://github.com/OscarGR5/MusicPlayer/blob/v0.8.0/CHANGELOG.md)
and [verification notes](https://github.com/OscarGR5/MusicPlayer/blob/v0.8.0/RELEASE_VERIFICATION.md)
for details.
