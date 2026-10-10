#!/usr/bin/env python3
"""Reproduce the geometric reference-only AP icon using the Python standard library.

This is fixture artwork, not the final branding of a generated customer app.
The image fills the square canvas; platform packaging supplies corner rounding.
"""
from __future__ import annotations
import binascii
import json
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
PATTERN = (
    '01110011110',
    '11011011011',
    '11011011011',
    '11111011110',
    '11011011000',
    '11011011000',
    '11011011000',
)


def png(size: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', binascii.crc32(kind + data) & 0xffffffff)
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            gx = int((x / size - .16) / (.68 / 11))
            gy = int((y / size - .28) / (.44 / 7))
            ink = .16 <= x/size < .84 and .28 <= y/size < .72 and 0 <= gx < 11 and 0 <= gy < 7 and PATTERN[gy][gx] == '1'
            rows.extend((235, 240, 251) if ink else (29, 40, 60))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b'')


def main() -> None:
    output = ROOT / 'apps/golden-reference-product/Resources/Assets.xcassets/AppIcon.appiconset'
    output.mkdir(parents=True, exist_ok=True)
    (output/'AppIcon-1024.png').write_bytes(png(1024))
    images = [{'filename':'AppIcon-1024.png', 'idiom':'universal', 'platform':'ios', 'size':'1024x1024'}]
    for points in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            size = points * scale
            filename = f'AppIcon-{size}.png'
            destination = output / filename
            if not destination.exists(): destination.write_bytes(png(size))
            images.append({'filename':filename, 'idiom':'mac', 'size':f'{points}x{points}', 'scale':f'{scale}x'})
    (output/'Contents.json').write_text(json.dumps({'images':images, 'info':{'author':'apple-protocol-dormant','version':1}}, indent=2)+'\n')

if __name__ == '__main__': main()
