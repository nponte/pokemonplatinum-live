"""Put a Pokémon Platinum game on the live map at pokemonplatinum.live.

    from pokemonplatinum_live import PlatLiveMap

    live = PlatLiveMap('my-agent')                    # pokemonplatinum.live
    ...                                               # after every step, from any loop (RL, LLM, by hand):
    live.update(env.map_id, env.x, env.y,             # where the player stands
                screen=env.screenshot(),              # optional: both DS screens, for the Screens tab
                party=env.party,                      # optional: national dex numbers, lead first
                badges=env.badges)                    # optional: the game's badge byte
    live.close()                                      # off the map

update() sends a move when any of these changed and a screen at most 4 times a second (the public map's limit); what
you leave out is not sent. An emulator that doesn't expose them can use read_state(read), which reads them from the
game's memory, given read(address, size) -> bytes (py-desmume: lambda a, n: bytes(emu.memory.unsigned.read_byte(a + i)
for i in range(n))).
"""
import io
import time

from .client import URL, Client
from .game import State, read_state

__all__ = ['PlatLiveMap', 'read_state', 'State', 'Client']

SCREENS_PER_SECOND = 4


def png(screen):
    """PNG bytes of a screen: PNG bytes already, a PIL image, or an array."""
    if isinstance(screen, (bytes, bytearray)):
        return bytes(screen)
    from PIL import Image
    image = screen if isinstance(screen, Image.Image) else Image.fromarray(screen)
    out = io.BytesIO()
    image.save(out, 'PNG')
    return out.getvalue()


class PlatLiveMap:
    def __init__(self, name, url=URL):
        self.name, self.client = name, Client(url)
        self.last, self.shown = None, 0.0

    def update(self, map_id, x, y, screen=None, party=None, badges=None):
        move = {'map_id': map_id, 'x': x, 'y': y}
        if party is not None:
            move['party'] = list(party)
        if badges is not None:
            move['badges'] = int(badges)
        if move != self.last:
            self.client.move(self.name, **move)
            self.last = move
        now = time.time()
        if screen is not None and now - self.shown >= 1 / SCREENS_PER_SECOND:
            self.shown = now
            self.client.screen(self.name, png(screen))

    def close(self):
        self.client.remove(self.name)
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
