#!/usr/bin/env python3
"""
generate_icons.py — creates minimal valid PNG icons for the PWA manifest.
Run once during build/deploy:  python3 generate_icons.py
Outputs: assets/icons/icon-192.png  and  assets/icons/icon-512.png
"""
import struct, zlib, os

def make_png(size: int, path: str):
    """Create a minimal single-colour PNG (dark bg + gradient text placeholder)."""
    # Background: #0a0a14  Accent: #3b82f6
    bg = (10, 10, 20)
    ac = (59, 130, 246)

    rows = []
    for y in range(size):
        row = b'\x00'   # filter type: None
        for x in range(size):
            # Draw a centred rounded-square accent shape
            cx, cy = size // 2, size // 2
            r = size * 0.38
            dx, dy = x - cx, y - cy
            if dx * dx + dy * dy < r * r:
                row += bytes(ac)
            else:
                row += bytes(bg)
        rows.append(row)

    raw = b''.join(rows)
    compressed = zlib.compress(raw, level=9)

    def chunk(name: bytes, data: bytes) -> bytes:
        c = struct.pack('>I', len(data)) + name + data
        crc = zlib.crc32(name + data) & 0xFFFFFFFF
        return c + struct.pack('>I', crc)

    ihdr = struct.pack('>IIBBBBB', size, size, 8, 2, 0, 0, 0)
    png  = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', compressed) + chunk(b'IEND', b'')

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    print(f'  ✓ {path}  ({size}×{size})')

if __name__ == '__main__':
    base = os.path.dirname(__file__)
    make_png(192, os.path.join(base, 'assets/icons/icon-192.png'))
    make_png(512, os.path.join(base, 'assets/icons/icon-512.png'))
    print('Icons generated.')
