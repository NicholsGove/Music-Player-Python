MUSIC PLAYLIST SORTER
CET3016 Enterprise Software Engineering, Assignment 2
Nichols Gove

A console program, written in Python, for managing music playlists. The user logs
in, loads playlists from a text file and can then add, change, rename, remove,
find duplicates, sort, shuffle, export and play the real mp3 files in the Music folder.


FILES IN THIS FOLDER
  main.py                   Start the program from here (login screen and main menu)
  auth.py                   Login check, 3 tries, then a 5 minute lock
  library.py                Song, Playlist and PlaylistLibrary classes (all playlist features)
  player.py                 Plays the mp3 files in the Music folder
  test_playlist_system.py   Automated tests (44 tests, Python unittest)
  playlists.txt             Playlist file that gets loaded with option 1
  test_results.txt          Output from the last full test run
  Music\                    The mp3 files the program can play


HOW TO RUN IT
  1. Open a terminal in this folder (in File Explorer, click the address bar, type cmd, press Enter).
  2. Optional: pip install pygame
       With pygame the song plays inside the program and option 14 can stop it.
       Without it the song opens in the normal Windows media player instead.
  3. python main.py
  4. Log in with username user123 and password Givemetheykey123


HOW TO RUN THE TESTS
  python -m unittest -v

  To save the results to a file:
  python -m unittest -v > test_results.txt 2>&1


MENU OPTIONS
  1  Load playlists from a file        8  Find duplicated songs
  2  View all playlists                9  Sort playlists by name (A-Z)
  3  Add a song to a playlist          10 Sort songs in each playlist by name (A-Z)
  4  Change song details               11 Shuffle songs in each playlist
  5  Rename a playlist                 12 Export playlists to a text file
  6  Remove a playlist and its songs   13 Play a song from the Music folder
  7  Remove a song from a playlist     14 Stop the music
                                       0  Log out and exit


PLAYLIST FILE FORMAT (playlists.txt)
  One song per line:   playlist | song name | singer | genre
  Example:             Road Trip | Skokiaan | Jimmy Dludlu | Afro Jazz
  Blank lines and lines starting with # are ignored. Broken lines are skipped.


FILES THE PROGRAM MAKES WHILE RUNNING
  exported_playlists.txt   Made by option 12. One line per playlist followed by its songs.
  login_lock.txt           Made after 3 wrong logins. Holds the time the lock ends.
                           The lock still works if the program is closed and opened again.


MANUAL TEST CHECKLIST (things the automated tests cannot hear or see)
  [ ] Play Skokiaan, Tote and 21 Sunnyway with option 13 and hear the music.
  [ ] Stop the music with option 14 (with pygame installed).
  [ ] Open exported_playlists.txt in Notepad and check it is easy to read.
  [ ] Check the password stays hidden while typing in Command Prompt.
  [ ] Type letters, empty answers and wrong option numbers into the menu. It should never crash.
