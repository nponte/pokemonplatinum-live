"""A player walking out of Twinleaf Town, to see the map work without a game:

    python -m pokemonplatinum_live.demo [broadcast url]       # default: pokemonplatinum.live
"""
import sys
import time

from .client import URL, Client

live = Client(sys.argv[1] if len(sys.argv) > 1 else URL)
# Twinleaf Town (map 411) north onto Route 201 (map 342), then east
path = ([(411, 110, 873 - i) for i in range(10)] + [(342, 110, 863 - i) for i in range(5)]
        + [(342, 110 + i, 858) for i in range(16)])
try:
    for map_id, x, y in path:
        live.move('demo', map_id=map_id, x=x, y=y, name='demo', party=[387], badges=0)
        time.sleep(0.4)
finally:
    live.remove('demo')
    live.close()
