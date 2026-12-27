"""How much contrast is on a face, measured on a still. Needs Pillow.

  python face_contrast.py still.png 300,410,340,450 420,410,460,450

The two rectangles are x0,y0,x1,y1 in pixels: first the bright side of the face, then the dark side.
Pick skin of the same tone in both. Prints the ratio and the difference in stops.
"""
import sys
from math import log2


def linear(v):
    """sRGB 0 to 1 into light. Dividing the raw 0 to 255 values gives the wrong answer: 188 and 99 look like 2:1 and are almost 4:1"""
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def brightness(im, box):
    data = im.crop(box).convert("RGB").tobytes()
    if not data: raise ValueError(f"empty rectangle: {box}")
    r, g, b = (sum(linear(v / 255) for v in data[k::3]) for k in range(3))
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / (len(data) / 3)


def contrast(im, bright, dark):
    a, b = brightness(im, bright), max(brightness(im, dark), 1e-4)
    return a / b, log2(max(a, 1e-4) / b)


if __name__ == "__main__":
    if len(sys.argv) != 4: print(__doc__); sys.exit(2)
    from PIL import Image
    boxes = [tuple(int(v) for v in s.split(",")) for s in sys.argv[2:]]
    ratio, stops = contrast(Image.open(sys.argv[1]).convert("RGB"), *boxes)
    print(f"{ratio:.1f}:1, {stops:.1f} stops")
