#!/usr/bin/env python3
"""Explicitly install or resume the pinned local Laya checkpoint."""
import fcntl
import json
import os
from pathlib import Path

from laya_categories import MODEL_FOLDER, MODEL_REVISION, MODEL_SHA256, verify_model_directory

REPO = 'aac6fef/laya-typed-decisions-mlx'
APP = Path(__file__).resolve().parents[3]


def main():
    from huggingface_hub import snapshot_download
    os.umask(0o077)
    root = APP / 'data' / 'models'
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    os.chmod(root, 0o700)
    dest = root / MODEL_FOLDER
    stage = root / ('.' + MODEL_FOLDER + '.staging')
    with (root / '.laya-bootstrap.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if dest.is_dir() and not dest.is_symlink():
            verify_model_directory(dest)
            print('Pinned Laya checkpoint already verified:', dest)
            return
        if dest.exists() or dest.is_symlink() or stage.is_symlink():
            raise ValueError('Refusing to overwrite a non-directory or symlink at the model path.')
        stage.mkdir(mode=0o700, exist_ok=True)
        snapshot_download(REPO, revision=MODEL_REVISION, local_dir=stage)
        verify_model_directory(stage)
        (stage / 'radar-model.json').write_text(json.dumps({'repo': REPO, 'revision': MODEL_REVISION, 'model_sha256': MODEL_SHA256}) + '\n')
        stage.rename(dest)
        print('Pinned Laya checkpoint verified:', dest)


if __name__ == '__main__':
    main()
