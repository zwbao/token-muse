"""A fixed repository link, never a URL derived from user data or a redirect.

Matrix generated once with python-qrcode, byte mode, version 3, ECC M,
mask 1, border 0. The final draw adds a four-module white quiet zone.
"""

from PIL import Image, ImageDraw

LINK = "https://github.com/zwbao/token-muse#readme"
MODULES = (
    "11111110101001000110001111111",
    "10000010010001001000001000001",
    "10111010111001101100101011101",
    "10111010010011100110001011101",
    "10111010001001101010001011101",
    "10000010110010101110101000001",
    "11111110101010101010101111111",
    "00000000001110101011100000000",
    "10100011001100011011000100101",
    "00111001110010011101111100011",
    "11011010101101110001101111101",
    "01110100101100110011010011000",
    "11000111011000010000001100001",
    "11001000101110011011101100011",
    "10101011010001010101011110001",
    "01011001010100001001101100000",
    "00010110011110010000111000001",
    "01011000001001011101001100111",
    "11100110101011010001000011001",
    "00010101100000101010101010000",
    "11111011011000001000111111010",
    "00000000100110011100100011101",
    "11111110110111010010101010001",
    "10000010011100101011100010001",
    "10111010000001101001111111010",
    "10111010000010010001110011101",
    "10111010110000011100010010011",
    "10000010001011011010100111000",
    "11111110110010101000100011001",
)


def stamp(im: Image.Image, scale: int, x: int, y: int, ink: str, *, module: int = 5) -> None:
    """Draw last, on an integer grid, so export resizing never blurs the modules."""
    pitch = module * scale
    size = (len(MODULES) + 8) * pitch
    left, top = x * scale - size // 2, y * scale - size // 2
    draw = ImageDraw.Draw(im)
    draw.rectangle((left, top, left + size - 1, top + size - 1), fill="white")
    for r, row in enumerate(MODULES, 4):
        for col, mark in enumerate(row, 4):
            if mark == "1":
                a, b = left + col * pitch, top + r * pitch
                draw.rectangle((a, b, a + pitch - 1, b + pitch - 1), fill=ink)
