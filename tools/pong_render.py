"""Pure helpers for interpreting the 8x8 Pong LED matrix.

Each paddle occupies exactly three active pixels in the outer column.
A missed ball adds a fourth pixel there; a collision would share one of
those three pixels and must NOT be painted over the paddle.
"""


def ball_visible(matrix, x, y):
    if not (0 <= x < 8 and 0 <= y < 8):
        return False
    if not (matrix & (1 << (8 * y + x))):
        return False
    if x in (0, 7):
        active_pixels = sum((matrix >> (8 * row + x)) & 1 for row in range(8))
        return active_pixels == 4
    return True
