"""OS advisory controller lock; shared with schema migration and offline tools."""
from pathlib import Path
from .common import require,StudioError

class ProcessLock:
    def __init__(self,root: Path):
        import os, stat
        path=root/'controller.lock'
        require(not path.is_symlink(),'unsafe_lock','Controller lock cannot be a symlink.')
        try:
            fd=os.open(path,os.O_RDWR|os.O_CREAT|getattr(os,'O_NOFOLLOW',0),0o600)
        except OSError as e:
            raise StudioError('unsafe_lock','Controller lock could not be opened safely.',409) from e
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd);raise StudioError('unsafe_lock','Controller lock must be a regular file.',409)
        self.f=os.fdopen(fd,'r+b');self.closed=False
        try:
            if __import__('os').name=='nt':
                import msvcrt
                # Lock byte 0 without writing first: Windows can lock past EOF, and a
                # write to a byte another handle holds raises PermissionError instead of
                # reaching the documented controller_busy refusal below.
                self.f.seek(0);msvcrt.locking(self.f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except (OSError,BlockingIOError):
            try:self.f.close()
            except OSError:pass  # the refusal below is the result; a close error adds nothing
            raise StudioError('controller_busy','Another controller is using this data directory. Use a different home or stop the other instance.',409)
    def close(self):
        if not self.closed:self.f.close();self.closed=True

    def __enter__(self):return self
    def __exit__(self,*args):self.close()
