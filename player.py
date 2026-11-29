"""
player.py plays the real mp3 files kept in the Music folder.
If pygame is installed the song plays inside the program and can be stopped
from the menu. If it is not, the file opens in the computer's normal media player  and plays it from there
"""
import os
import subprocess
import sys
from pathlib import Path


class MusicPlayer:
    """Finds the mp3 file for a song and plays it.
    Args:
    Music: the folder that holds the mp3 files.
    """

    def __init__(self, folder):
        self.folder = Path(folder)
        self._mixer = None  # pygame's player, only set up the first time a song is played

    def find_file(self, song_name):
        """Return the mp3 whose file name contains the song name (capitals ignored), or None.
        For Example "Skokiaan" finds "3. Skokiaan (Album Version).mp3"
        """
        wanted = song_name.strip().lower()
        if not wanted or not self.folder.is_dir():
            return None
        return next((f for f in sorted(self.folder.glob("*.mp3")) if wanted in f.stem.lower()), None)

    def _get_mixer(self):
        #Start pygame's mixer once. Returns None if pygame is missing or there is no sound device
        if self._mixer is None:
            try:
                os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1") 
                import pygame
                pygame.mixer.init()
                self._mixer = pygame.mixer.music
            except Exception:  # any problem here just means we use the normal media player instead
                self._mixer = False
        return self._mixer or None 

    @property
    def mode(self):
        #Short text saying where the music will be heard
        return "inside the program" if self._get_mixer() else "in your normal media player"

    def play(self, song_name):
        #Play a song. Returns the mp3 file being played, or None if there is no file for it
        path = self.find_file(song_name)
        if path is None:
            return None
        mixer = self._get_mixer()
        if mixer:
            mixer.load(str(path))
            mixer.play()
        elif os.name == "nt":  # Windows
            os.startfile(path)
        else:                  # Mac or Linux
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])
        return path

    def stop(self):
        #Stop the music if it is playing inside the program. Returns True if it was stopped
        if self._mixer:
            self._mixer.stop()
            return True
        return False
"""Songs that are in the Music file and are playable successfully:
   Tote
   Skokiaan
   End of a love Affair
   21 Sunnyway
   Don't stop being kind
"""