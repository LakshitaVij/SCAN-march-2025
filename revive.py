import pygame
from inspect import signature, Parameter

class PygameLifeSupport:
    """
    Keeps pygame + the display surface alive across modules.
    Auto-revives if any test kills pygame or the display surface.
    """

    def __init__(self, width=1366, height=768):
        self.width = width
        self.height = height
        self.ensure_alive()

    def ensure_alive(self):
        if not pygame.get_init():
            pygame.init()

        if not pygame.display.get_init():
            pygame.display.init()

        screen = pygame.display.get_surface()
        if screen is None:
            screen = pygame.display.set_mode((self.width, self.height))
        else:
            try:
                screen.blit(pygame.Surface((1, 1)), (0, 0))
            except pygame.error:
                pygame.display.quit()
                pygame.display.init()
                screen = pygame.display.set_mode((self.width, self.height))

        pygame.display.flip()
        return screen

    def _call_test(self, fn):
        screen = self.ensure_alive()

        # Not callable? Skip safely
        if not callable(fn):
            print("⚠️ Test entry is not callable — skipping")
            return None

        try:
            sig = signature(fn)
            has_params = any(
                p.kind in (Parameter.POSITIONAL_ONLY,
                           Parameter.POSITIONAL_OR_KEYWORD,
                           Parameter.KEYWORD_ONLY)
                for p in sig.parameters.values()
            )

            if has_params:
                return fn(screen)
            else:
                return fn()

        except TypeError:
            return fn()

    def protect(self, test_name, test_fn):
        self.ensure_alive()
        result = None

        try:
            result = self._call_test(test_fn)
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            result = None

        self.ensure_alive()

        if result is not None and not isinstance(result, dict):
            print(f"⚠️ {test_name} returned non-dict (got {type(result)})")

        return result
