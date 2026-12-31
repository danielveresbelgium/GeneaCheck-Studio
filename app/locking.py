"""OS-owned leases, independent of SQLite's own byte range."""

import os
from contextlib import contextmanager
from functools import wraps


class Locked(OSError):
    pass


@contextmanager
def lease(path, exclusive):
    from .local_files import project_file
    with project_file(path).open("rb") as f:
        if os.name == "nt":
            import ctypes, msvcrt
            from ctypes import wintypes

            lock = ctypes.WinDLL("kernel32", use_last_error=True).LockFileEx
            handle = wintypes.HANDLE(msvcrt.get_osfhandle(f.fileno()))
            # OVERLAPPED with OffsetHigh=1073741824, outside SQLite lock page.
            ov = (ctypes.c_size_t * 5)()
            ctypes.c_uint32.from_buffer(
                ov, 2 * ctypes.sizeof(ctypes.c_size_t) + 4
            ).value = 1073741824
            if not lock(handle, 3 if exclusive else 1, 0, 1, 0, ctypes.byref(ov)):
                err = ctypes.get_last_error()
                if err == 33:
                    raise Locked("cli.busy")
                raise ctypes.WinError(err)
        else:
            import fcntl

            try:
                fcntl.flock(
                    f, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB
                )
            except BlockingIOError:
                raise Locked("project.locked")
        yield


def serialized(fn):
    @wraps(fn)
    def write(project, *args, **kwargs):
        if getattr(project, "_leased", False):
            return fn(project, *args, **kwargs)
        with lease(project.path, True):
            return fn(project, *args, **kwargs)

    return write
