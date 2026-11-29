"""
main.py
Start the program from here:   python main.py. I made a Bat fil called Player Start so that i dont have to type on cmd prompt to save time. (I was lazy)
Also it gives the CMD a clean window to have the player only
"""
import functools
import getpass
from pathlib import Path

from auth import Authenticator
from library import PlaylistLibrary, clean
from player import MusicPlayer

# Every file is looked for next to this script, so the program works
# no matter which folder it is started from.
HERE = Path(__file__).resolve().parent
DEFAULT_PLAYLIST_FILE = "playlists.txt"
DEFAULT_EXPORT_FILE = "exported_playlists.txt"
LOCK_FILE = HERE / "login_lock.txt"
MUSIC_FOLDER = HERE / "Music"


def ask(prompt, default=""):
    #Ask the user something. Pressing Enter without typing gives back the default
    hint = f" [{default}]" if default else ""
    return input(f"{prompt}{hint}: ").strip() or default


def confirm(question):
    #Ask a yes/no question. Returns True only if the answer starts with y
    return ask(f"{question} (y/n)").lower().startswith("y")


def full_path(name):
    #Turn a file name into a full path. Plain names are put next to main.py
    path = Path(name)
    return path if path.is_absolute() else HERE / path


def login(auth):
    """Basically its made to ask for the username and password until they are right or the user gets locked out for like 5 minutes tops.
    Args:
    auth: the Authenticator that checks the details.
    Returns: True once the user is logged in, False if they are locked out.
    """
    print("WELCOME TO MUSIC PLAYLIST SORTER BRO")
    while not auth.is_locked:
        username = input("Username: ").strip()
        password = getpass.getpass("Password (hidden): ")
        if auth.check(username, password):
            print(f"\nLogin successful. Welcome Bro, {username}!")
            return True
        if not auth.is_locked:
            print(f"Wrong username or password bro. Try again Bro ({auth.attempts_left} attempt(s) left).\n")
    print(f"\nToo many failed attempts bro. You are locked out for {auth.minutes_left} minute(s) bro. "
          "Please try again later bro.")
    return False


def needs_playlists(method):
    #Decorator for menu options that only make sense when there are playlists loaded
    @functools.wraps(method)  # keeps the original name and docstring
    def wrapper(self):
        if not self.library.playlists:
            print("There are no playlists yet bro. Load a file (option 1) or add a song (option 3) first.")
            return None
        return method(self)
    return wrapper


class PlaylistApp:
    """The console menu. Each menu option runs one small method of this class.

    Args:
    library: the PlaylistLibrary to work on a new empty one if not given
    player: the MusicPlayer to use one pointing at the music folder if not given
    """

    def __init__(self, library=None, player=None):
        self.library = library or PlaylistLibrary()
        self.player = player or MusicPlayer(MUSIC_FOLDER)
        # Menu text and the method it runs, in one list, so the option numbers
        # and the actions can never get out of step.
        self.options = [
            ("Load playlists from a file", self.load),
            ("View all playlists", self.view),
            ("Add a song to a playlist", self.add_song),
            ("Change song details in a playlist", self.change_song),
            ("Rename a playlist", self.rename),
            ("Remove a playlist and all its songs", self.remove_playlist),
            ("Remove a song from a playlist", self.remove_song),
            ("Find duplicated songs", self.duplicates),
            ("Sort playlists by name (A-Z)", self.sort_playlists),
            ("Sort songs in each playlist by name (A-Z)", self.sort_songs),
            ("Shuffle songs in each playlist", self.shuffle),
            ("Export playlists to a text file", self.export),
            ("Play a song from the Music folder", self.play),
            ("Stop the music", self.stop),
        ]

    def run(self):
        #Keep showing the menu and running the chosen option until the user picks 0
        while True:
            print("\n================ MAIN MENU ================")
            for number, (text, _) in enumerate(self.options, 1):
                print(f"Option {number:>2}. {text}")
            print("Option  0. Log out and exit")
            choice = input("Choose an option: ").strip()
            if choice == "0":
                self.player.stop()
                print("You have been logged out fam. Bye, See you later bro!")
                return
            if not choice.isdigit() or not 1 <= int(choice) <= len(self.options):
                print("Please type one of the option numbers shown above.")
                continue
            text, action = self.options[int(choice) - 1]
            print(f"\n--- {text} ---")
            try:
                action()
            except FileNotFoundError as error:
                print(f"Sorry bro, that file could not be found: {error.filename}")
            except (ValueError, LookupError, OSError) as error:
                # Mistakes like a wrong name or an empty answer just show a message and bring the menu back, so the program does not crash.
                print(f"Sorry, {error}")

    ### helpers used by several options 

    def pick_playlist(self, prompt="Playlist name"):
        """Show the playlist names, ask for one and return that Playlist."""
        print("Playlists: " + ", ".join(p.name for p in self.library.playlists))
        return self.library.get(ask(prompt))

    def pick_song(self, playlist):
        """Show the songs in a playlist, ask for one and return that Song."""
        print("Songs: " + (", ".join(s.name for s in playlist.songs) or "(none)"))
        return self.library.get_song(playlist.name, ask("Song name"))

    ### the menu options 

    def load(self):
        #Option 1: load (download) playlists from a text file
        if self.library.playlists and not confirm("This replaces the playlists you have now. Continue?"):
            return
        path = full_path(ask("File to load", DEFAULT_PLAYLIST_FILE))
        skipped = self.library.load_from_file(path)
        print(f"Loaded {len(self.library.playlists)} playlist(s) with "
              f"{self.library.song_count} song(s) from {path.name}.")
        if skipped:
            print(f"{skipped} line(s) were not in the right format and were skipped.")

    @needs_playlists
    def view(self):
        #Option 2: show every playlist and its songs. [mp3] marks songs that can be played
        for playlist in self.library.playlists:
            print(f"\n{playlist.name} ({len(playlist)} song(s))")
            for i, song in enumerate(playlist.songs, 1):
                mark = "  [mp3]" if self.player.find_file(song.name) else ""
                print(f"   {i}. {song}{mark}")
            if not playlist.songs:
                print("   (empty)")

    def add_song(self):
        #Option 3: add a song. A new playlist is made if the name is not found
        if self.library.playlists:
            print("Playlists: " + ", ".join(p.name for p in self.library.playlists))
        name = clean(ask("Playlist name"), "Playlist name")
        is_new = not self.library.has(name)
        song = self.library.add_song(name, ask("Song name"), ask("Singer"), ask("Genre"))
        print(f"Added '{song}' to {name}." + (" (new playlist created)" if is_new else ""))

    @needs_playlists
    def change_song(self):
        #Option 4: change a song's name, singer and genre. Press Enter to keep a value
        playlist = self.pick_playlist()
        song = self.pick_song(playlist)
        old = str(song)
        self.library.change_song(playlist.name, song.name, ask("New song name", song.name),
                                 ask("New singer", song.singer), ask("New genre", song.genre))
        print(f"Changed '{old}' to '{song}'.")

    @needs_playlists
    def rename(self):
        #Option 5: rename a playlist
        playlist = self.pick_playlist("Playlist to rename")
        old = playlist.name
        self.library.rename_playlist(old, ask("New name"))
        print(f"'{old}' is now called '{playlist.name}'.")

    @needs_playlists
    def remove_playlist(self):
        #Option 6: delete a playlist and all of its songs (asks to confirm first)
        playlist = self.pick_playlist("Playlist to remove")
        if confirm(f"Remove '{playlist.name}' and its {len(playlist)} song(s)?"):
            self.library.remove_playlist(playlist.name)
            print(f"'{playlist.name}' has been removed.")
        else:
            print("Nothing was removed.")

    @needs_playlists
    def remove_song(self):
        #Option 7: remove a song from the playlist the user names
        playlist = self.pick_playlist()
        song = self.pick_song(playlist)
        self.library.remove_song(playlist.name, song.name)
        print(f"Removed '{song}' from {playlist.name}.")

    @needs_playlists
    def duplicates(self):
        #Option 8: list duplicated songs and every playlist that has one
        found = self.library.find_duplicates()
        if not found:
            print("No duplicated songs were found.")
            return
        for song, places in found.items():
            where = ", ".join(f"{name} (x{times})" if times > 1 else name for name, times in places.items())
            print(f" - {song} appears in: {where}")
        names = sorted({name for places in found.values() for name in places}, key=str.lower)
        print("\nPlaylists that have a duplicated song: " + ", ".join(names))

    @needs_playlists
    def sort_playlists(self):
        #Option 9: sort the playlists A to Z
        self.library.sort_playlists()
        print("Playlists sorted: " + ", ".join(p.name for p in self.library.playlists))

    @needs_playlists
    def sort_songs(self):
        #Option 10: sort the songs in every playlist A to Z, then show the result
        self.library.sort_songs()
        print("Songs in each playlist are now sorted A to Z.")
        self.view()

    @needs_playlists
    def shuffle(self):
        #Option 11: shuffle the songs in every playlist, then show the result
        self.library.shuffle_songs()
        print("Songs in each playlist have been shuffled.")
        self.view()

    @needs_playlists
    def export(self):
        #Option 12: export everything to a text file and show what was written
        path = self.library.export_to_file(full_path(ask("Export file name", DEFAULT_EXPORT_FILE)))
        print(f"Exported to {path}\n")
        print(path.read_text(encoding="utf-8"))

    @needs_playlists
    def play(self):
        #Option 13: play the real mp3 of a song picked from a playlist
        playlist = self.pick_playlist()
        song = self.pick_song(playlist)
        path = self.player.play(song.name)
        if path:
            print(f"Now playing {path.name} {self.player.mode}.")
        else:
            print(f"There is no mp3 for '{song.name}' in the Music folder. Songs marked [mp3] can be played.")

    def stop(self):
        #Option 14: stop the song playing inside the program
        if self.player.stop():
            print("Music stopped bro.")
        else:
            print("Nothing is playing inside the program bro. If the song opened in your media player, stop it there.")


def main():
    #Log the user in, then open the menu
    try:
        if login(Authenticator(lock_file=LOCK_FILE)):
            PlaylistApp().run()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram closed.")


if __name__ == "__main__":
    main()
