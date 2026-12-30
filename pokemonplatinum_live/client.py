"""The map's messages, sent by hand: what PlatLiveMap (the wrapper) sends for you.

    from pokemonplatinum_live import Client
    live = Client()                                           # pokemonplatinum.live
    live.move('astra', map_id=411, x=110, y=873, party=[387], badges=0b1)
    live.screen('astra', png_bytes)                           # shows on the Screens tab
    live.remove('astra')                                      # gone from the map

Send a move when the tile, map, party or badges change; the server keeps each player's last move for pages that open
later. A failed send drops the connection and the next call opens a new one, so a map that is down never stops a game.
"""
import base64
import json
import time

import websocket

URL = 'wss://pokemonplatinum.live/broadcast'


class Client:
    def __init__(self, url=URL, timeout=5):
        self.url, self.timeout, self.ws = url, timeout, None

    def _send(self, message):
        message['timestamp'] = int(time.time() * 1000)
        try:
            if self.ws is None:
                self.ws = websocket.create_connection(self.url, timeout=self.timeout)
            self.ws.send(json.dumps(message))
            return True
        except (OSError, websocket.WebSocketException):
            self.close()
            return False

    def move(self, id, map_id, x, y, name=None, z=None, party=None, badges=None, icon=None, step=None):
        """Where the player stands: its map and its tile (Platinum's own x, y). party: national dex numbers, lead
        first. badges: the game's badge byte (a bit per BADGE_ID: Coal 0, Forest 1, Cobble 2, Fen 3, Relic 4, Mine 5,
        Icicle 6, Beacon 7). icon: the name of a sheet in public/sprites/players/ (default: the trainer)."""
        message = {'type': 'spriteMove', 'id': id, 'name': name or str(id), 'map_id': map_id,
                   'global_x': x, 'global_y': y}
        for key, value in (('z_level', z), ('party', party), ('badges', badges), ('iconName', icon), ('step', step)):
            if value is not None:
                message[key] = value
        return self._send(message)

    def screen(self, id, png, name=None):
        """The player's screen, as PNG bytes (both DS screens in one image, or just the top one)."""
        frame = 'data:image/png;base64,' + base64.b64encode(png).decode()
        return self._send({'type': 'frameUpdate', 'id': id, 'name': name or str(id), 'frame': frame})

    def remove(self, id):
        return self._send({'type': 'spriteRemove', 'id': id})

    def close(self):
        if self.ws is not None:
            try:
                self.ws.close()
            except (OSError, websocket.WebSocketException):
                pass
            self.ws = None
