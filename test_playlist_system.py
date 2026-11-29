"""
test_playlist_system is where all the automated tests for the music Playlist sorter are.
To run them open cmd in this folder and type:   python -m unittest -v

It tests the login and lockout, loading the file, adding, changing, renaming and removing, duplicates, sorting, shuffling, exporting, finding the mp3 files and the menu itself.
Every test runs in its own temporary folder so the real playlists.txt and Music folder never get touched.
"""
import io
import random
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import main
from auth import Authenticator
from library import PlaylistLibrary
from player import MusicPlayer

GOOD_USER, GOOD_PASS = "user123", "Givemetheykey123"

# A small playlist file that most of the tests use. I put a broken line in it on purpose, plus a duplicate across two playlists (with different capitals) and a duplicate inside one playlist
SAMPLE = """# test playlist file
Road Trip | Skokiaan | Jimmy Dludlu | Afro Jazz
Road Trip | Africa | Toto | Rock
Jazz | skokiaan | jimmy dludlu | Afro Jazz
Jazz | Tote | Jimmy Dludlu | Afro Jazz

this line is broken
Chill | Shape of You | Ed Sheeran | Pop
Chill | Pata Pata | Miriam Makeba | Afro Pop
Chill | Pata Pata | Miriam Makeba | Afro Pop
"""


class FakeClock:
    #A clock i can move forward by hand, so the lock tests dont have to wait 5 real minutes

    def __init__(self):
        #Starts the fake time at 1000 seconds
        self.now = 1000.0

    def __call__(self):
        #Gives back the fake time, the same way time.time() would
        return self.now


class TempFolderTest(unittest.TestCase):
    #Base class that gives every test its own temporary folder with the sample playlists already loaded

    def setUp(self):
        #Runs before every test. Makes the temp folder, writes SAMPLE into it and loads it
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.sample_file = self.folder / "playlists.txt"
        self.sample_file.write_text(SAMPLE, encoding="utf-8")
        self.lib = PlaylistLibrary()
        self.skipped = self.lib.load_from_file(self.sample_file)

    def names(self):
        #Playlist names in the order they are in right now
        return [p.name for p in self.lib.playlists]

    def songs(self, playlist):
        """Song names of one playlist in the order they are in right now
        args:
        playlist: the name of the playlist to look at
        Returns: a list of the song names
        """
        return [s.name for s in self.lib.get(playlist).songs]


class TestAuthentication(unittest.TestCase):
    #Tests for the user login with 3 tries and the 5 minute lock

    def setUp(self):
        #Every test gets a fresh Authenticator that uses the fake clock
        self.clock = FakeClock()
        self.auth = Authenticator(clock=self.clock)

    def fail_logins(self, times):
        """Types a wrong password this many times
        args:
        times: how many wrong tries to make
        """
        for _ in range(times):
            self.auth.check(GOOD_USER, "wrong password")

    def test_correct_details_log_in(self):
        #user123 and Givemetheykey123 should let you in
        self.assertTrue(self.auth.check(GOOD_USER, GOOD_PASS))

    def test_wrong_username_or_password_is_refused(self):
        #A wrong password or a wrong username both get refused, and each one uses up a try
        self.assertFalse(self.auth.check(GOOD_USER, "nope"))
        self.assertFalse(self.auth.check("admin", GOOD_PASS))
        self.assertEqual(self.auth.attempts_left, 1)

    def test_password_is_case_sensitive(self):
        #The same password in small letters must not work
        self.assertFalse(self.auth.check(GOOD_USER, GOOD_PASS.lower()))

    def test_success_resets_the_counter(self):
        #After 2 wrong tries a right one should give you all 3 tries back
        self.fail_logins(2)
        self.assertTrue(self.auth.check(GOOD_USER, GOOD_PASS))
        self.assertEqual(self.auth.attempts_left, 3)

    def test_locked_for_five_minutes_after_three_failures(self):
        #3 wrong tries locks you out for 5 minutes
        self.fail_logins(3)
        self.assertTrue(self.auth.is_locked)
        self.assertEqual(self.auth.minutes_left, 5)
        # even the right password gets refused while its locked
        self.assertFalse(self.auth.check(GOOD_USER, GOOD_PASS))

    def test_still_locked_just_before_five_minutes(self):
        #At 4 minutes 59 seconds you should still be locked
        self.fail_logins(3)
        self.clock.now += 299
        self.assertTrue(self.auth.is_locked)

    def test_unlocks_after_five_minutes(self):
        #Once the 5 minutes are up you can log in again
        self.fail_logins(3)
        self.clock.now += 301
        self.assertFalse(self.auth.is_locked)
        self.assertTrue(self.auth.check(GOOD_USER, GOOD_PASS))

    def test_lock_is_kept_after_restarting_the_program(self):
        #Closing and opening the program again doesnt get rid of the lock, because its saved to a file
        with tempfile.TemporaryDirectory() as temp:
            lock = Path(temp) / "lock.txt"
            first = Authenticator(lock_file=lock, clock=self.clock)
            for _ in range(3):
                first.check("x", "y")
            reopened = Authenticator(lock_file=lock, clock=self.clock)
            self.assertTrue(reopened.is_locked)

    def test_password_is_not_stored_in_plain_text(self):
        #Checks the real password is not written anywhere in the code of auth.py, only the hash is
        source = Path(main.__file__).with_name("auth.py").read_text(encoding="utf-8")
        code_lines = [line for line in source.splitlines() if not line.strip().startswith("#")]
        self.assertNotIn(f'"{GOOD_PASS}"', "\n".join(code_lines))


class TestLoadingFile(TempFolderTest):
    #Tests for loading (downloading) the playlists from a given file

    def test_playlists_and_songs_are_loaded(self):
        #The 3 playlists and 7 songs in SAMPLE should all be loaded
        self.assertEqual(self.names(), ["Road Trip", "Jazz", "Chill"])
        self.assertEqual(self.lib.song_count, 7)

    def test_broken_lines_are_skipped_not_crashing(self):
        #The broken line in SAMPLE gets skipped and counted, it doesnt crash the program
        self.assertEqual(self.skipped, 1)

    def test_missing_file_raises_and_keeps_current_playlists(self):
        #Loading a file that doesnt exist gives an error and leaves the playlists that were already loaded alone
        with self.assertRaises(FileNotFoundError):
            self.lib.load_from_file(self.folder / "not_there.txt")
        self.assertEqual(len(self.lib.playlists), 3)

    def test_file_saved_by_notepad_with_bom(self):
        #Notepad sometimes puts a hidden mark at the start of a file, this makes sure it still loads properly
        bom_file = self.folder / "bom.txt"
        bom_file.write_text("﻿Mine | Tote | Jimmy Dludlu | Afro Jazz\n", encoding="utf-8")
        self.lib.load_from_file(bom_file)
        self.assertEqual(self.names(), ["Mine"])


class TestAddAndChangeSongs(TempFolderTest):
    #Tests for feature 1 (add a song) and feature 2 (change song details)

    def test_add_song_to_existing_playlist(self):
        #Adding to a playlist that already exists puts the song at the end, even if the name is typed in small letters
        self.lib.add_song("road trip", "Jerusalema", "Master KG", "Afro House")
        self.assertEqual(self.songs("Road Trip")[-1], "Jerusalema")

    def test_add_song_creates_new_playlist(self):
        #Adding to a playlist that doesnt exist yet makes a new one
        self.lib.add_song("Workout", "Eye of the Tiger", "Survivor", "Rock")
        self.assertIn("Workout", self.names())

    def test_empty_or_invalid_details_are_refused(self):
        #Empty details or ones with the | character get refused and nothing gets added
        for bad in [("Jazz", "", "Singer", "Genre"), ("Jazz", "Song", "  ", "Genre"),
                    ("", "Song", "Singer", "Genre"), ("Jazz", "A | B", "Singer", "Genre")]:
            with self.assertRaises(ValueError):
                self.lib.add_song(*bad)
        self.assertEqual(self.lib.song_count, 7)

    def test_change_all_song_details(self):
        #Changing the name, singer and genre all at once
        self.lib.change_song("Road Trip", "Africa", "Rosanna", "Toto Band", "Soft Rock")
        song = self.lib.get_song("Road Trip", "Rosanna")
        self.assertEqual((song.name, song.singer, song.genre), ("Rosanna", "Toto Band", "Soft Rock"))

    def test_blank_values_keep_old_details(self):
        #Leaving something blank keeps what was there before
        self.lib.change_song("Road Trip", "Africa", new_genre="Pop Rock")
        song = self.lib.get_song("Road Trip", "Africa")
        self.assertEqual((song.singer, song.genre), ("Toto", "Pop Rock"))

    def test_bad_new_value_leaves_song_unchanged(self):
        #If one of the new values is bad then none of the changes happen
        with self.assertRaises(ValueError):
            self.lib.change_song("Road Trip", "Africa", "New name", "Bad | singer", "")
        self.assertIsNotNone(self.lib.get("Road Trip").find_song("Africa"))

    def test_changing_missing_song_raises(self):
        #Trying to change a song that isnt in the playlist gives an error
        with self.assertRaises(LookupError):
            self.lib.change_song("Road Trip", "Not a song", "x")


class TestRenameAndRemove(TempFolderTest):
    #Tests for feature 3 (rename a playlist), feature 4 (remove a playlist) and feature 5 (remove a song)

    def test_rename_playlist(self):
        #Chill gets renamed to Sunday Chill and the old name is gone
        self.lib.rename_playlist("Chill", "Sunday Chill")
        self.assertIn("Sunday Chill", self.names())
        self.assertNotIn("Chill", self.names())

    def test_rename_to_existing_name_is_refused(self):
        #You cant rename a playlist to a name thats already taken, capitals dont matter
        with self.assertRaises(ValueError):
            self.lib.rename_playlist("Chill", "jazz")

    def test_rename_missing_playlist_raises(self):
        #Renaming a playlist that doesnt exist gives an error
        with self.assertRaises(LookupError):
            self.lib.rename_playlist("Nothing", "Something")

    def test_remove_playlist_removes_its_songs(self):
        #Removing Chill takes its 3 songs away with it
        self.lib.remove_playlist("Chill")
        self.assertNotIn("Chill", self.names())
        self.assertEqual(self.lib.song_count, 4)

    def test_remove_song_from_named_playlist(self):
        #Removing Africa from Road Trip leaves only Skokiaan in there
        self.lib.remove_song("Road Trip", "africa")
        self.assertEqual(self.songs("Road Trip"), ["Skokiaan"])

    def test_remove_missing_song_raises(self):
        #Removing a song that isnt in that playlist gives an error
        with self.assertRaises(LookupError):
            self.lib.remove_song("Jazz", "Africa")


class TestDuplicates(TempFolderTest):
    #Tests for feature 6, finding duplicated songs in one or more playlists

    def test_duplicate_across_playlists_ignoring_capitals(self):
        #Skokiaan is in Road Trip and in Jazz (in small letters there) so it should still be found
        found = self.lib.find_duplicates()
        self.assertEqual(found["Skokiaan by Jimmy Dludlu"], {"Road Trip": 1, "Jazz": 1})

    def test_duplicate_inside_one_playlist(self):
        #Pata Pata is in Chill twice
        self.assertEqual(self.lib.find_duplicates()["Pata Pata by Miriam Makeba"], {"Chill": 2})

    def test_songs_that_are_not_duplicated_are_left_out(self):
        #Africa is only there once so it shouldnt show up
        self.assertNotIn("Africa by Toto", self.lib.find_duplicates())

    def test_no_duplicates_gives_empty_result(self):
        #After taking out the extra copies there should be no duplicates left
        self.lib.remove_song("Jazz", "Skokiaan")
        self.lib.remove_song("Chill", "Pata Pata")
        self.assertEqual(self.lib.find_duplicates(), {})


class TestSortingAndShuffling(TempFolderTest):
    #Tests for feature 7 (sort playlists), feature 8 (sort songs) and feature 9 (shuffle)

    def test_sort_playlists_by_name(self):
        #Playlists should come out A to Z
        self.lib.sort_playlists()
        self.assertEqual(self.names(), ["Chill", "Jazz", "Road Trip"])

    def test_sort_songs_in_each_playlist_ignoring_capitals(self):
        #Songs come out A to Z in every playlist, and a song starting with a small letter still goes in the right place
        self.lib.add_song("Road Trip", "apple", "Someone", "Pop")
        self.lib.sort_songs()
        self.assertEqual(self.songs("Road Trip"), ["Africa", "apple", "Skokiaan"])
        self.assertEqual(self.songs("Chill"), ["Pata Pata", "Pata Pata", "Shape of You"])

    def test_shuffle_keeps_the_same_songs(self):
        #Shuffling only changes the order, no song gets lost or added
        before = {p.name: sorted(map(str, p.songs)) for p in self.lib.playlists}
        self.lib.shuffle_songs()
        after = {p.name: sorted(map(str, p.songs)) for p in self.lib.playlists}
        self.assertEqual(before, after)

    def test_shuffle_changes_the_order(self):
        #With 10 songs the order should actually be different after a shuffle
        for number in range(10):
            self.lib.add_song("Big", f"Song {number}", "Singer", "Pop")
        original = self.songs("Big")
        self.lib.shuffle_songs(random.Random(7))  # i used a fixed seed so the test gives the same result every time
        self.assertNotEqual(self.songs("Big"), original)
        self.assertCountEqual(self.songs("Big"), original)


class TestExport(TempFolderTest):
    #Tests for feature 10, exporting the playlists and their songs to a text file

    def test_each_line_is_playlist_followed_by_its_songs(self):
        #Each line should be the playlist name and then its songs, with the totals at the top
        out = self.lib.export_to_file(self.folder / "export.txt")
        lines = out.read_text(encoding="utf-8").splitlines()
        self.assertIn("Road Trip: 1. Skokiaan by Jimmy Dludlu (Afro Jazz); 2. Africa by Toto (Rock)", lines)
        self.assertTrue(any(line.startswith("Chill: ") for line in lines))
        self.assertIn("3 playlist(s), 7 song(s)", lines)

    def test_empty_playlist_is_shown_clearly(self):
        #A playlist with no songs shows (no songs) instead of just being blank
        self.lib.remove_song("Road Trip", "Skokiaan")
        self.lib.remove_song("Road Trip", "Africa")
        out = self.lib.export_to_file(self.folder / "export.txt")
        self.assertIn("Road Trip: (no songs)", out.read_text(encoding="utf-8"))


class TestMusicPlayer(unittest.TestCase):
    #Tests for the extra feature, finding the real mp3 file for a song. No sound gets played in here

    def setUp(self):
        #Makes a temp Music folder with 2 empty pretend mp3 files in it
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.music = Path(temp.name)
        for name in ["3. Skokiaan (Album Version).mp3", "2. Tote (Album Version).mp3"]:
            (self.music / name).write_bytes(b"")
        self.player = MusicPlayer(self.music)

    def test_finds_mp3_by_song_name(self):
        #skokiaan in small letters should still find the Skokiaan mp3
        self.assertEqual(self.player.find_file("skokiaan").name, "3. Skokiaan (Album Version).mp3")

    def test_unknown_or_empty_song_has_no_file(self):
        #A song with no mp3 or an empty name gives back None and doesnt try to play anything
        self.assertIsNone(self.player.find_file("Africa"))
        self.assertIsNone(self.player.find_file("   "))
        self.assertIsNone(self.player.play("Africa"))

    def test_missing_music_folder_does_not_crash(self):
        #If the Music folder isnt there it just gives back None
        self.assertIsNone(MusicPlayer(self.music / "nope").find_file("Tote"))


class TestConsoleSystem(TempFolderTest):
    #System tests. Basically these drive the real login and menu with typed answers, like a user would

    def run_menu(self, answers):
        """Runs the menu with a list of typed answers and gives back everything it printed
        args:
        answers: the things the user would type, in order
        Returns: all the text the menu printed out
        """
        app = main.PlaylistApp(player=MusicPlayer(self.folder))
        output = io.StringIO()
        with patch("builtins.input", side_effect=answers), redirect_stdout(output):
            app.run()
        return app, output.getvalue()

    def test_login_screen_accepts_good_details(self):
        #Typing the right details on the login screen lets you in
        with patch("builtins.input", side_effect=[GOOD_USER]), \
             patch("getpass.getpass", side_effect=[GOOD_PASS]), redirect_stdout(io.StringIO()):
            self.assertTrue(main.login(Authenticator(clock=FakeClock())))

    def test_login_screen_locks_after_three_wrong_tries(self):
        #3 wrong tries on the real login screen shows the 5 minute lock message
        auth = Authenticator(clock=FakeClock())
        output = io.StringIO()
        with patch("builtins.input", side_effect=["a", "b", "c"]), \
             patch("getpass.getpass", side_effect=["1", "2", "3"]), redirect_stdout(output):
            self.assertFalse(main.login(auth))
        self.assertIn("locked out for 5 minute(s)", output.getvalue())

    def test_load_sort_and_export_through_the_menu(self):
        #Loads the file, sorts the playlists and exports them, all through the menu options
        export_file = self.folder / "menu_export.txt"
        app, _ = self.run_menu(["1", str(self.sample_file), "9", "12", str(export_file), "0"])
        lines = export_file.read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines[3].startswith("Chill:"))  # its sorted so Chill comes first
        self.assertEqual(len(app.library.playlists), 3)

    def test_menu_handles_wrong_input_without_crashing(self):
        #Wrong option numbers, letters and picking options with nothing loaded all just show a message
        _, printed = self.run_menu(["99", "abc", "2", "5", "0"])
        self.assertIn("Please type one of the option numbers", printed)
        self.assertIn("There are no playlists yet", printed)

    def test_menu_shows_friendly_message_for_unknown_playlist(self):
        #Asking to remove a playlist that doesnt exist shows a friendly message instead of crashing
        _, printed = self.run_menu(["1", str(self.sample_file), "6", "Nothing", "0"])
        self.assertIn("there is no playlist called 'Nothing'", printed)


if __name__ == "__main__":
    unittest.main(verbosity=2)

# that took me 1 month to complete