# SPDX-License-Identifier: GPL-2.0-or-later
import os
import pathlib
import re
import tempfile
from qgis.PyQt.QtCore import QLockFile

LIMIT = 6 * 1024**3
PREFIX = 'shima_online_v25_'
MARKER = '.shima-ortho-v1'
IMAGE = re.compile(r'(?:[0-9a-f]{32}|[0-9a-f]{64})\.tif(?:\.aux\.xml|\.ovr|\.msk)?')


def lease(folder):
    lock = QLockFile(str(folder / '.session.lock'))
    lock.setStaleLockTime(0)  # A long-running QGIS session is still active.
    return lock if lock.tryLock(0) else None


def discard(folder, lock):
    try:
        for item in folder.iterdir():
            if IMAGE.fullmatch(item.name):
                item.unlink(missing_ok=True)
        (folder / MARKER).unlink(missing_ok=True)
    except OSError:
        pass  # Keep marker to retry files still open in GDAL.
    finally:
        lock.unlock()
    try:
        folder.rmdir()
    except OSError:
        pass


def recover():
    for folder in pathlib.Path(tempfile.gettempdir()).glob(PREFIX + '*'):
        try:
            if folder.is_symlink() or folder.resolve() != folder.absolute():
                continue
            if hasattr(os, 'getuid') and folder.stat().st_uid != os.getuid():
                continue
            if not (folder / MARKER).is_file():
                continue
            lock = lease(folder)
            if lock is not None:
                discard(folder, lock)
        except OSError:
            continue


class OrthoCache:
    def __init__(self):
        self.folder = None
        self.lock = None
        self.visible = frozenset()
        self.pending = frozenset()

    def open(self):
        if self.folder is None:
            recover()
            folder = pathlib.Path(tempfile.mkdtemp(prefix=PREFIX))
            lock = lease(folder)
            if lock is None:
                raise OSError('オルソ一時フォルダをロックできません。')
            (folder / MARKER).touch()
            self.folder, self.lock = folder, lock
        return self.folder

    def reserve(self, size, protected):
        files = [(p.stat(), p) for p in self.folder.glob('*.tif')
                 if IMAGE.fullmatch(p.name)]
        excess = sum(s.st_size for s, _ in files) + size - LIMIT
        for stat, path in sorted(files, key=lambda pair: pair[0].st_mtime):
            if excess <= 0:
                return
            if path in protected or path in self.visible or path in self.pending:
                continue
            try:
                path.unlink()
            except OSError:
                continue
            excess -= stat.st_size
        if excess > 0:
            raise OSError('オルソ一時キャッシュの容量上限に達しました。')

    def close(self):
        if self.folder is not None:
            discard(self.folder, self.lock)
            self.folder = self.lock = None
