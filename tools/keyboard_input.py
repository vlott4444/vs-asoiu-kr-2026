"""Layout-independent keyboard actions for the interactive SoC bridge."""


def is_reset_keydown(event, pygame):
    """Recognize physical R on any layout, and conventional logical 'r'."""
    if event.type != pygame.KEYDOWN:
        return False
    if getattr(event, 'repeat', 0):
        return False
    physical_r = getattr(pygame, 'KSCAN_R', 21)
    return (event.key == pygame.K_r or
            getattr(event, 'scancode', None) == physical_r)
