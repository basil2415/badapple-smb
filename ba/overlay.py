"""The strip under the game showing what both controller ports are sending."""
import numpy as np

W, H = 192, 30
LIT, OFF, BODY = (255, 80, 64), (78, 78, 86), (32, 32, 38)
# bit (0=Right ... 7=A): x, y, width, height inside one 88x26 pad
BUTTONS = {
    0: (18, 10, 7, 6), 1: (4, 10, 7, 6), 2: (11, 16, 7, 6), 3: (11, 4, 7, 6),     # d-pad
    4: (46, 15, 10, 4), 5: (32, 15, 10, 4),                                        # start, select
    6: (61, 12, 9, 9), 7: (74, 12, 9, 9),                                          # B, A
}

def _origin(port):
    return 4 + port * 96, 2

def centre(port, bit):
    ox, oy = _origin(port)
    x, y, w, h = BUTTONS[bit]
    return ox + x + w // 2, oy + y + h // 2

def strip(pad1, pad2):
    """(H, W, 3) image for the two button bytes."""
    img = np.zeros((H, W, 3), np.uint8)
    for port, byte in enumerate((pad1, pad2)):
        ox, oy = _origin(port)
        img[oy:oy + 26, ox:ox + 88] = BODY
        img[oy + 10:oy + 16, ox + 11:ox + 18] = OFF      # middle of the d-pad
        for bit, (x, y, w, h) in BUTTONS.items():
            img[oy + y:oy + y + h, ox + x:ox + x + w] = LIT if byte >> bit & 1 else OFF
    return img
