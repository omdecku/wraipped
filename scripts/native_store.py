"""Read native SQLite through a private, WAL-aware copy; never open a live DB for writing."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import sqlite3
import tempfile
import stat


def signature(path):
    try:
        s = path.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError('Native SQLite links are not followed')
        return s.st_size, s.st_mtime_ns
    except FileNotFoundError:
        return None


@contextmanager
def snapshot(path):
    """Reject a moving copy. immutable=1 on the source would silently ignore its WAL."""
    path = Path(path)
    wal = Path(str(path) + '-wal')
    with tempfile.TemporaryDirectory(prefix='wraipped-sqlite-') as folder:
        target = Path(folder) / path.name
        for attempt in range(2):
            before = signature(path), signature(wal)
            if before[0] is None:
                raise FileNotFoundError(path)
            shutil.copyfile(path, target)
            target_wal = Path(str(target) + '-wal')
            if before[1] is not None:
                shutil.copyfile(wal, target_wal)
            elif target_wal.exists():
                target_wal.unlink()
            if before == (signature(path), signature(wal)):
                break
        else:
            raise OSError('Native SQLite changed during both snapshot attempts')
        db = sqlite3.connect(target.as_uri() + '?mode=ro', uri=True)
        try:
            db.execute('PRAGMA query_only=ON')
            yield db
        finally:
            db.close()


def columns(db, table):
    # Table names come only from literals in our adapters.
    return {row[1] for row in db.execute('PRAGMA table_info(' + table + ')')}
