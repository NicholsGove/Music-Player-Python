"""
library is the data side of the program. A Song, a Playlist that holds songs, and a 
PlaylistLibrary that holds every playlist and does the jobs from theassignment: 
load, add, change, rename, remove, duplicates, sort, shuffle and export
"""
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

SEPARATOR = "|"  # this splits the fields on each line of the playlist file


def clean(text, what):
    """Its ment to trim what the user typed and make sure it can be used 

    args:
    text: the raw text.
    what: name of the field, only used in the error message (e.g. "Singer").
    Returns:
    The text without spaces at the start or end.
    Raises:
    ValueError: if it is empty or has the | character used in the file.
    """
    text = (text or "").strip()
    if not text:
        raise ValueError(f"{what} cannot be empty.")
    if SEPARATOR in text:
        raise ValueError(f"{what} cannot contain the '{SEPARATOR}' character.")
    return text


@dataclass
class Song:
    #One song with its name, singer and genre.
    name: str
    singer: str
    genre: str

    @property
    def key(self):
        #Name and singer in lower case. Two songs with the same key count as duplicates
        return (self.name.lower(), self.singer.lower())

    def __str__(self):
        return f"{self.name} by {self.singer} ({self.genre})"


@dataclass
class Playlist:
    #A playlist: a name plus a list of Song objects
    name: str
    songs: list = field(default_factory=list)

    def find_song(self, song_name):
        #Return the first song with this name (capitals ignored), or None if it is not here
        wanted = song_name.strip().lower()
        return next((s for s in self.songs if s.name.lower() == wanted), None)

    def __len__(self):
        return len(self.songs)


class PlaylistLibrary:
    #Holds all the playlists and does every operation picked from the menu

    def __init__(self):
        self.playlists = []

    @property
    def song_count(self):
        #Total number of songs over all playlists
        return sum(len(p) for p in self.playlists)

    def has(self, name):
        #True if a playlist with this name exists (capitals ignored)
        return any(p.name.lower() == name.strip().lower() for p in self.playlists)

    def get(self, name):
        """Return the playlist with this name.
        Raises:
        LookupError: if there is no playlist with that name.
        """
        for playlist in self.playlists:
            if playlist.name.lower() == name.strip().lower():
                return playlist
        raise LookupError(f"there is no playlist called '{name.strip()}'.")

    def get_song(self, playlist_name, song_name):
        #Return a song from a playlist. Raises LookupError if either one is missing.
        song = self.get(playlist_name).find_song(song_name)
        if song is None:
            raise LookupError(f"'{song_name.strip()}' is not in the playlist '{playlist_name.strip()}'.")
        return song

    def load_from_file(self, path):
        """load playlists from a text file, replacing whatever is loaded now.

        Each line is:  playlist | song name | singer | genre
        Blank lines and lines starting with # are ignored. Broken lines areskipped and counted instead of crashing the program.

        Args:
        path: the file to read.
        Returns:
        How many broken lines were skipped.
        Raises:
        FileNotFoundError: if the file does not exist (nothing is changed then).
        """
        # utf-8-sig copes with files saved in Windows Notepad, which can add a hidden mark at the start.
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
        self.playlists = []
        skipped = 0
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [part.strip() for part in line.split(SEPARATOR)]
            if len(parts) != 4 or not all(parts):
                skipped += 1
                continue
            self.add_song(*parts)
        return skipped

    def add_song(self, playlist_name, name, singer, genre):
        """Add a song to a playlist. The playlist is created first if it does not exist.

        Returns:
        The new Song.
        Raises:
        ValueError: if any of the details are empty or invalid.
        """
        playlist_name = clean(playlist_name, "Playlist name")
        song = Song(clean(name, "Song name"), clean(singer, "Singer"), clean(genre, "Genre"))
        if not self.has(playlist_name):
            self.playlists.append(Playlist(playlist_name))
        self.get(playlist_name).songs.append(song)
        return song

    def change_song(self, playlist_name, song_name, new_name="", new_singer="", new_genre=""):
        """Change a song's name, singer and/or genre. Anything left blank keeps its old value.
        Returns:
        The changed Song.
        """
        song = self.get_song(playlist_name, song_name)

        def pick(new_value, old_value, what):
            # small helper only used here: blank means "keep the old one"
            return clean(new_value, what) if new_value.strip() else old_value

        # Work out all three values first, so a bad value cannot leave the song half changed.
        name = pick(new_name, song.name, "Song name")
        singer = pick(new_singer, song.singer, "Singer")
        genre = pick(new_genre, song.genre, "Genre")
        song.name, song.singer, song.genre = name, singer, genre
        return song

    def rename_playlist(self, old_name, new_name):
        #Rename a playlist. Raises ValueError if another playlist already has the new name
        playlist = self.get(old_name)
        new_name = clean(new_name, "New playlist name")
        if self.has(new_name) and new_name.lower() != playlist.name.lower():
            raise ValueError(f"a playlist called '{new_name}' already exists.")
        playlist.name = new_name
        return playlist

    def remove_playlist(self, name):
        #Delete a playlist together with all the songs in it. Returns the removed playlist
        playlist = self.get(name)
        self.playlists.remove(playlist)
        return playlist

    def remove_song(self, playlist_name, song_name):
        #Remove one song from a playlist. Returns the removed song
        song = self.get_song(playlist_name, song_name)
        self.get(playlist_name).songs.remove(song)
        return song

    def find_duplicates(self):
        """Find songs that appear more than once, in one playlist or across several.

        Returns:
            A dict like {"Skokiaan by Jimmy Dludlu": {"Road Trip": 1, "Jazz Evenings": 1}} showing each duplicated song and how many times it is in each playlist.
        """
        counts = defaultdict(Counter)  # song key -> {playlist name: times}
        labels = {}                    # song key -> how to show the song
        for playlist in self.playlists:
            for song in playlist.songs:
                counts[song.key][playlist.name] += 1
                labels.setdefault(song.key, f"{song.name} by {song.singer}")
        return {labels[key]: dict(where) for key, where in counts.items() if sum(where.values()) > 1}

    def sort_playlists(self):
        #Sort the playlists A to Z by name (capitals ignored)
        self.playlists.sort(key=lambda p: p.name.lower())

    def sort_songs(self):
        #Sort the songs inside every playlist A to Z by song name (capitals ignored)
        for playlist in self.playlists:
            playlist.songs.sort(key=lambda s: s.name.lower())

    def shuffle_songs(self, rng=random):
        #Shuffle the songs inside every playlist.  what does the shuffling. The tests pass random.Random(seed) so the result can be checked.
        
        for playlist in self.playlists:
            rng.shuffle(playlist.songs)

    def export_to_file(self, path):
        """Save all playlists to a text file. Each line is a playlist name followed by its songs.

        Returns: The Path of the file that was written.
        """
        lines = [f"Music Playlist Export ({datetime.now():%d/%m/%Y %H:%M})",
                 f"{len(self.playlists)} playlist(s), {self.song_count} song(s)", ""]
        for playlist in self.playlists:
            songs = "; ".join(f"{i}. {song}" for i, song in enumerate(playlist.songs, 1))
            lines.append(f"{playlist.name}: {songs or '(no songs)'}")
        path = Path(path)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path
