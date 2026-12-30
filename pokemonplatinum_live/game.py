"""What the map shows, read from Pokémon Platinum's memory (US, revision 0). `read(address, size)` returns that many
bytes of the DS's main memory, from any emulator.

The game keeps a pointer to its save data at 0x02101D40. Past it: the player's map id, z, x and y as four u32s at
+0x1294 (x, y are tiles across the region, or within an interior's own grid), the badge byte at +0x96, the party size
at +0xB0 and the party at +0xB4, 236 bytes a Pokémon. A Pokémon's first 128 bytes after its 8-byte header are
encrypted (Gen 4: XOR with an LCG seeded by its checksum) and shuffled in four blocks by its personality value; the
species is the first two bytes of block A.
"""
from collections import namedtuple

SAVE_POINTER = 0x02101D40
POSITION, BADGES, PARTY_SIZE, PARTY = 0x1294, 0x96, 0xB0, 0xB4
SLOT = 236
BOX_DECRYPTED = 0x2               # flags at +4: the game has this Pokémon decrypted in place while it works on it
ORDERS = ['ABCD', 'ABDC', 'ACBD', 'ACDB', 'ADBC', 'ADCB', 'BACD', 'BADC', 'BCAD', 'BCDA', 'BDAC', 'BDCA',
          'CABD', 'CADB', 'CBAD', 'CBDA', 'CDAB', 'CDBA', 'DABC', 'DACB', 'DBAC', 'DBCA', 'DCAB', 'DCBA']


def u32(read, address):
    return int.from_bytes(read(address, 4), 'little')


def save(read):
    """The save data's address, or None before the game has loaded it."""
    pointer = u32(read, SAVE_POINTER)
    return pointer if 0x02000000 <= pointer < 0x02400000 else None


def position(read):
    """(map_id, x, y), or None while there is no save loaded."""
    base = save(read)
    if base is None:
        return None
    map_id, _, x, y = (u32(read, base + POSITION + 4 * i) for i in range(4))
    return (map_id, x, y) if 0 < map_id < 600 and x < 4096 and y < 4096 else None


def badges(read):
    base = save(read)
    return None if base is None else read(base + BADGES, 1)[0]


def xor(data, seed):
    """Gen 4's stream cipher: each u16 XORed with the high half of an LCG seeded by `seed`."""
    out = bytearray(data)
    for i in range(0, len(out), 2):
        seed = (seed * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
        word = int.from_bytes(out[i:i + 2], 'little') ^ (seed >> 16)
        out[i:i + 2] = word.to_bytes(2, 'little')
    return bytes(out)


def species(slot):
    """The national dex number of a 236-byte party slot (0: empty)."""
    pid = int.from_bytes(slot[0:4], 'little')
    flags = int.from_bytes(slot[4:6], 'little')
    data = slot[8:136] if flags & BOX_DECRYPTED else xor(slot[8:136], int.from_bytes(slot[6:8], 'little'))
    block_a = ORDERS[((pid & 0x3E000) >> 13) % 24].index('A')
    return int.from_bytes(data[block_a * 32:block_a * 32 + 2], 'little')


def party(read):
    """The party as national dex numbers, lead first."""
    base = save(read)
    if base is None:
        return None
    size = min(read(base + PARTY_SIZE, 1)[0], 6)
    return [n for n in (species(read(base + PARTY + i * SLOT, SLOT)) for i in range(size)) if 0 < n <= 493]


State = namedtuple('State', 'map_id x y party badges')


def read_state(read):
    """Where the player stands, its party and its badges, or None before the game has loaded its save."""
    here = position(read)
    return None if here is None else State(*here, party(read), badges(read))
