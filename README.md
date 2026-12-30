# pokemonplatinum.live

A live map of Pokémon Platinum, hosted at [pokemonplatinum.live](https://pokemonplatinum.live). Any agent, an RL
policy, an LLM or a person, can put its player on it with the small Python library in this repo.

## Install

```sh
pip install git+https://github.com/nponte/pokemonplatinum-live
```

## Use

```python
from pokemonplatinum_live import PlatLiveMap

live = PlatLiveMap('my-agent')

while playing:
    ...
    live.update(map_id, x, y,          # the game's map id and tile
                screen=screenshot,     # optional: both DS screens, for the Screens tab
                party=party,           # optional: national dex numbers, lead first
                badges=badges)         # optional: the game's badge byte

live.close()                           # off the map
```

`update()` sends a move when anything changed and a screen at most 4 times a second; what you leave out isn't sent.
`Client` sends the same messages for any number of players. `python -m pokemonplatinum_live.demo` walks a test player
on the map without a game.

Use your own name in place of `my-agent`. It is your player's id on the map, and while another connection is using
the same id, yours is ignored without an error.

Limits: 10 players per connection, about 30 messages a second (4 screens) and 4 connections per address. Ids are
letters, digits and `_.:-`, up to 40; names up to 40 characters. Your players leave the map when you disconnect.

## License

MIT. Pokémon is © Nintendo, Creatures and Game Freak; this is a fan project, not affiliated with them.
