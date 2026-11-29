"""
auth is the login side of the music Playlist sorter
It checks the username and password, counts wrong tries and locks the user out for five minutes after three failed attempts.
"""
import hashlib
import hmac
import math
import time
from pathlib import Path

# The only account the system accepts. I keep a SHA-256 hash of the password
# ("Givemetheykey123") instead of the password itself, so anyone reading the
# source code cannot just see it.
VALID_USERNAME = "user123"
PASSWORD_HASH = "304ab1acf4cff56c565da38e8c0ccd8fe59352451d3ac01e54cdd996dde9b1f3"


class Authenticator:
    """Checks login details and handles the lockout.

    Args:
        max_attempts: wrong tries allowed before the lock starts (3).
        lock seconds: how long the lock lasts in seconds (300 = 5 minutes).
        lock file: optional file where the lock end time is saved, so closing and reopening the program does not get rid of the lock.
        clock: function that gives the current time. The tests pass in a fake clock so they do not have to wait five real minutes.
    """

    def __init__(self, max_attempts=3, lock_seconds=300, lock_file=None, clock=time.time):
        self.max_attempts = max_attempts
        self.lock_seconds = lock_seconds
        self.lock_file = Path(lock_file) if lock_file else None
        self.clock = clock
        self.failed_attempts = 0
        self.locked_until = self._read_lock_file()

    @staticmethod
    def hash_text(text):
        #eturns the SHA-256 hash of some text as a hex string
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    @property
    def is_locked(self):
        #True while the lock time has not run out yet
        return self.clock() < self.locked_until

    @property
    def minutes_left(self):
        #Minutes left on the lock, is rounded up so it never says 0 while locked
        return math.ceil(max(0, self.locked_until - self.clock()) / 60)

    @property
    def attempts_left(self):
        #How many more wrong tries the user has before getting locked
        return self.max_attempts - self.failed_attempts

    def check(self, username, password):
        """Check one login attempt.

        Args:
        username: what the user typed as the username.
        password: what the user typed as the password.
        Returns:
        True if both are right and the account is not locked, otherwise False.
        """
        if self.is_locked:
            return False
        # compare_digest takes the same time for a close guess and a bad one, so nobody can work out the password by timing the check.
        name_ok = hmac.compare_digest(username.encode("utf-8"), VALID_USERNAME.encode("utf-8"))
        pass_ok = hmac.compare_digest(self.hash_text(password), PASSWORD_HASH)
        if name_ok and pass_ok:
            self.failed_attempts = 0
            return True
        self.failed_attempts += 1
        if self.failed_attempts >= self.max_attempts:
            self._lock()
        return False

    def _lock(self):
        #Start the lock and reset the counter, so after five minutes the user gets 3 fresh tries
        self.locked_until = self.clock() + self.lock_seconds
        self.failed_attempts = 0
        if self.lock_file:
            self.lock_file.write_text(str(self.locked_until), encoding="utf-8")

    def _read_lock_file(self):
        #Read the saved lock end time. Gives 0 if there is no file or it is unreadable
        if not self.lock_file:
            return 0.0
        try:
            return float(self.lock_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return 0.0
