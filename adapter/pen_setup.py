"""Explicit, pinned Linux x86-64 NVIDIA setup. Never invoked by a normal install or login."""

import argparse
import fcntl
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

from pen_local import MODEL, ROOT, RUN, SOCKET

RELEASE = 'https://github.com/ggml-org/llama.cpp/releases/download/b13604/'
RUNTIME = (
    (
        'cudart-llama-b13604-bin-ubuntu-cuda-12.8-x64.tar.gz',
        '94bf11288e492c9150e781fda0fdda5f7f2ce565dd8fb1d6da6c86c8244ecee5',
    ),
    (
        'llama-b13604-bin-ubuntu-cuda-12.8-x64.tar.gz',
        'b77186bc392700b68f9311bb98b4b8ae6fdd4d204137d0604b86e8c51fd3b33f',
    ),
)
WEIGHTS = (
    'https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/'
    '3885219b6810b007914f3a7950a8d1b469d598a5/' + MODEL.name
)
DIGEST = '6f5d30666c2d8ae16a306e616d95341dcf3cc46810df84d7e6f5a7d1e4c1b293'


def verify(path, digest):
    h = hashlib.sha256()
    with path.open('rb') as src:
        for block in iter(lambda: src.read(4 << 20), b''):
            h.update(block)
    if h.hexdigest() != digest:
        raise ValueError(f'Checksum mismatch: {path.name}. Refusing to use it.')


def download(url, path, digest):
    if path.exists():
        verify(path, digest)
        return
    partial = path.with_suffix('.part')
    print('Fetching', path.name, flush=True)
    subprocess.run(
        [
            'curl',
            '-q',
            '--proto',
            '=https',
            '--proto-redir',
            '=https',
            '-fL',
            '--retry',
            '3',
            '--continue-at',
            '-',
            '--output',
            str(partial),
            url,
        ],
        check=True,
    )
    try:
        verify(partial, digest)
    except ValueError:
        partial.unlink()
        raise
    partial.replace(path)


def runtime():
    target = ROOT / 'cuda'
    if (target / 'runtime.json').is_file():
        return
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp) / 'cuda'
        stage.mkdir()
        for name, digest in RUNTIME:
            archive = ROOT / name
            download(RELEASE + name, archive, digest)
            subprocess.run(
                ['tar', '--no-same-owner', '-xzf', str(archive), '-C', str(stage)], check=True
            )
        (server,) = stage.rglob('llama-server')
        dirs = {server.parent, *(lib.parent for lib in stage.rglob('*.so*'))}
        env = {'HOME': str(ROOT), 'PATH': '/usr/bin', 'LD_LIBRARY_PATH': os.pathsep.join(map(str, dirs))}
        devices = subprocess.run(
            [server, '--list-devices'],
            env=env,
            check=True,
            timeout=30,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        ).stdout
        if 'CUDA0' not in devices:
            raise ValueError('llama.cpp did not detect CUDA0. Check your NVIDIA driver.')
        config = {
            'bin': str(target / server.relative_to(stage)),
            'libs': os.pathsep.join(str(target / d.relative_to(stage)) for d in sorted(dirs)),
        }
        (stage / 'runtime.json').write_text(json.dumps(config))
        stage.rename(target)
    for name, _ in RUNTIME:
        (ROOT / name).unlink()


def main(args):
    parser = argparse.ArgumentParser(
        prog='hyperhand pen-setup',
        description='Install Qwen3.5-9B + llama.cpp CUDA for Pen. Linux x86-64, NVIDIA, ~6.8 GB download.',
    )
    parser.add_argument(
        '--yes', action='store_true', help='confirm the optional download without a prompt'
    )
    opt = parser.parse_args(args)
    os.umask(0o077)
    try:
        if platform.system() != 'Linux' or platform.machine() != 'x86_64':
            raise ValueError('This Pen preset requires Linux x86-64.')
        if not all(shutil.which(cmd) for cmd in ('curl', 'tar', '/usr/bin/nvidia-smi')):
            raise ValueError('Install curl, GNU tar and an NVIDIA driver with nvidia-smi first.')
        if len(os.fsencode(SOCKET)) >= 108:
            raise ValueError('The local socket path is too long for Linux.')
        total = subprocess.check_output(
            ['/usr/bin/nvidia-smi', '--query-gpu=memory.total', '--format=csv,noheader,nounits'],
            timeout=10,
            text=True,
        )
        if int(total.splitlines()[0]) < 7900:
            raise ValueError('This preset requires an NVIDIA GPU with 8 GB VRAM or more.')
        if (
            not opt.yes
            and input('Download and verify llama.cpp CUDA + Qwen (~6.8 GB)? [y/N] ').lower() != 'y'
        ):
            return 1
        RUN.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (RUN / 'setup').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if not MODEL.exists() and shutil.disk_usage(ROOT).free < 9_000_000_000:
                raise ValueError('Free at least 9 GB of disk space first.')
            runtime()
            MODEL.parent.mkdir(mode=0o700, exist_ok=True)
            download(WEIGHTS, MODEL, DIGEST)
            tmp = RUN / 'settings.tmp'
            tmp.write_text(json.dumps({'backend': 'cuda', 'flash': 'on'}))
            tmp.replace(ROOT / 'settings.json')
        print('Pen ready. Open hyperhand and enter /pen true.')
        return 0
    except (EOFError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print('Pen setup stopped:', exc)
        return 1
