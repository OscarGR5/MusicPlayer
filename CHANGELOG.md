# Changelog

## 0.9.0 - 2026-12-04

- Redesigned the library, sidebar, player bar, and statistics with rounded
  surfaces, clearer selection and focus states, and a compact song table.
- The player, playback controls, and active navigation use an accessible
  accent derived from the loaded track's cached cover. Missing or monochrome
  artwork uses the default blue accent.
- Added GTK transitions for artwork, library and statistics navigation, and
  the play/pause button shape. Motion follows the desktop's animation setting.
- The default window is 1248 × 768, with a 720 × 400 minimum.
- Added [before-and-after screenshots](README.md#screenshots) using a generated
  library and listening history.

## 0.8.0 - 2026-12-04

- All Songs opens newest first and can be sorted in either direction by
  **Date Added**. Existing songs use file creation time where available, with
  modification time as a fallback. New imports record when MusicPlayer
  first adds them.
- **Play** and **Shuffle** now appear together in All Songs and playlists.
  Play starts in the library's selected sort order or the playlist's saved
  order. Shuffle starts with a randomly chosen playable song.
- Shuffle, repeat, volume, and mute are restored when MusicPlayer reopens.
  Existing saved volume carries over automatically.

## 0.7.0 - 2026-10-29

First release, licensed under the [MIT License](LICENSE).

- Native GTK4 interface with a dark appearance and a permanent player bar.
- Recursive local music scanning, incremental library refresh, metadata, and
  embedded cover artwork for MP3, FLAC, M4A, Ogg/OGA, Opus, and WAV.
- Search and column sorting, including numeric duration sorting.
- Persistent playlists with saved ordering, temporary column sorting, and a
  **Saved order** button that restores the stored order without clearing search.
- Playback queue snapshots, shuffle, repeat, seeking, volume, and mute.
- Listening-history tracking with qualified plays and actual listening time;
  monthly and all-time statistics with charts and song/artist/album rankings.
- GNOME MPRIS integration and an optional user-local desktop launcher.
- Memory-leak and playback reliability fixes, including retired table-row
  cleanup, buffering/pause handling, and cancellation of pending seeks.
- Tested application-owned file chooser to avoid the unresolved upstream GTK
  portal shutdown crash.
- Playlist sorting and scroll improvements, with selection preservation,
  return-to-top after sorting, and independently scrolling sidebar content.
