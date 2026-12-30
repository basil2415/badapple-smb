"""The fast-forward marker: two triangles and '4x' in a small dark box, as a grey image."""
import numpy as np

W, H, SCALE = 29, 11, 4
GLYPHS = {
    ">": ["#....", "##...", "###..", "####.", "###..", "##...", "#...."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "x": [".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
}

def image():
    img = np.zeros((H, W), np.uint8)
    x = 2
    for c, gap in ((">", 0), (">", 3), ("4", 1), ("x", 0)):
        for row, line in enumerate(GLYPHS[c]):
            for col, bit in enumerate(line):
                if bit == "#":
                    img[2 + row, x + col] = 255
        x += 5 + gap
    return img.repeat(SCALE, 0).repeat(SCALE, 1)

def pgm():
    img = image()
    return b"P5 %d %d 255\n" % (img.shape[1], img.shape[0]) + img.tobytes()
