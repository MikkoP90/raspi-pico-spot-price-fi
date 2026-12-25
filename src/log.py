"""Print messages and, on the board, keep them in a small file on flash.

write() never raises: a logging problem must not stop the program.
"""

import os
import sys

path = None  # main.py sets this; None means print only
max_bytes = 4000  # per file; one older file is kept as well
stamp = str  # returns the text put in front of each line


def write(message, error=None):
    """Log a message. Give error to add where in the code it happened."""
    try:
        line = f"{stamp()} {message}".strip()
        if error is not None:
            line = f"{line}\n{_details(error)}".rstrip()
        print(line)
        if path is not None:
            _rotate()
            with open(path, "a") as file:
                file.write(line + "\n")
    except Exception as failure:
        print("could not log:", failure)


def _details(error):
    if not hasattr(sys, "print_exception"):  # not MicroPython
        return f"{type(error).__name__}: {error}"
    import io

    text = io.StringIO()
    sys.print_exception(error, text)
    return text.getvalue()


def _rotate():
    try:
        if os.stat(path)[6] < max_bytes:
            return
    except OSError:  # no file yet
        return
    os.rename(path, path + ".old")
