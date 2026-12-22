"""Optional: regenerate the README loop and website animation with Pillow, no fonts or profile needed."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'adapter'))
from gravity_dots import BITS, DARK
from night_grips import rows


def image(phase):
    frame = Image.new('P', (400, 390))
    frame.putpalette(bytes.fromhex('0d1117' + ''.join(c[1:] for c in DARK)))
    draw = ImageDraw.Draw(frame)
    for y, line in enumerate(rows(1, phase)):
        for x, (char, color) in enumerate(line):
            if char == ' ':
                continue
            for j, pair in enumerate(BITS):
                for k, bit in enumerate(pair):
                    if ord(char) & bit:
                        a, b = 16 + x * 10 + k * 5, 16 + y * 20 + j * 5
                        draw.ellipse((a, b, a+3, b+3), color+1)
    return frame


if __name__ == '__main__':
    # The website uses a transparent 10 × 6 atlas for its two-second CSS loop.
    frames = [image((i + 12) % 60) for i in range(60)]
    frames[0].save(Path(__file__).with_name('night.gif'), save_all=True,
                   append_images=frames[1:], duration=[30, 30, 40]*20, loop=0, optimize=False)
    sheet = Image.new('P', (4000, 2340))
    sheet.putpalette(frames[0].getpalette())
    for i, frame in enumerate(frames):
        sheet.paste(frame, ((i % 10) * 400, (i // 10) * 390))
    sheet.save(Path(__file__).resolve().parents[1] / 'docs' / 'night.png',
               transparency=0, optimize=True)
