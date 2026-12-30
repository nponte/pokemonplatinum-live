"""python -m unittest discover tests"""
import unittest

from pokemonplatinum_live import PlatLiveMap, game, read_state

BASE = 0x0226D300                 # where the fake save data sits


def encrypted_slot(species, pid, checksum=0xBEEF):
    """A party slot as the game stores it: block A (species first) placed by the pid's order, XORed by checksum."""
    blocks = {letter: bytearray(32) for letter in 'ABCD'}
    blocks['A'][0:2] = species.to_bytes(2, 'little')
    order = game.ORDERS[((pid & 0x3E000) >> 13) % 24]
    data = game.xor(b''.join(bytes(blocks[c]) for c in order), checksum)      # the cipher is its own inverse
    return pid.to_bytes(4, 'little') + b'\0\0' + checksum.to_bytes(2, 'little') + data + bytes(game.SLOT - 136)


class Memory:
    def __init__(self, map_id=411, x=110, y=873, badges=0b10011, party=((387, 0x12345678), (396, 0x0003E000))):
        self.bytes = {}
        self.put(game.SAVE_POINTER, BASE.to_bytes(4, 'little'))
        self.walk(map_id, x, y)
        self.put(BASE + game.BADGES, bytes([badges]))
        self.put(BASE + game.PARTY_SIZE, bytes([len(party)]))
        for i, (species, pid) in enumerate(party):
            self.put(BASE + game.PARTY + i * game.SLOT, encrypted_slot(species, pid))

    def put(self, address, data):
        for i, b in enumerate(data):
            self.bytes[address + i] = b

    def walk(self, map_id, x, y):
        for i, value in enumerate((map_id, 0, x, y)):
            self.put(BASE + game.POSITION + 4 * i, value.to_bytes(4, 'little'))

    def read(self, address, size):
        return bytes(self.bytes.get(address + i, 0) for i in range(size))


class FakeClient:
    def __init__(self):
        self.sent = []

    def move(self, id, **move):
        self.sent.append(('move', id, move))

    def screen(self, id, png):
        self.sent.append(('screen', id, png[:4]))

    def remove(self, id):
        self.sent.append(('remove', id))

    def close(self):
        pass


class Test(unittest.TestCase):
    def test_reads_position_badges_and_party(self):
        memory = Memory()
        self.assertEqual(read_state(memory.read), (411, 110, 873, [387, 396], 0b10011))
        self.assertEqual(game.position(memory.read), (411, 110, 873))

    def test_nothing_before_the_save_loads(self):
        memory = Memory()
        memory.put(game.SAVE_POINTER, bytes(4))
        self.assertIsNone(read_state(memory.read))

    def test_a_move_only_when_something_changed(self):
        live = PlatLiveMap('my-agent')
        live.client = FakeClient()
        for y in (873, 873, 872, 872, 871):
            live.update(411, 110, y)
        self.assertEqual([m[2]['y'] for m in live.client.sent], [873, 872, 871])
        self.assertNotIn('party', live.client.sent[0][2])          # only what was given
        live.update(411, 110, 871, party=[143], badges=0xFF)
        self.assertEqual(live.client.sent[-1][2], {'map_id': 411, 'x': 110, 'y': 871, 'party': [143], 'badges': 0xFF})
        live.close()
        self.assertEqual(live.client.sent[-1], ('remove', 'my-agent'))

    def test_screens_at_most_four_a_second(self):
        from PIL import Image
        live = PlatLiveMap('my-agent')
        live.client = FakeClient()
        for _ in range(10):
            live.update(411, 110, 873, screen=Image.new('RGB', (256, 384)))
        screens = [m for m in live.client.sent if m[0] == 'screen']
        self.assertEqual(screens, [('screen', 'my-agent', b'\x89PNG')])

    def test_state_straight_into_update(self):
        memory = Memory()
        live = PlatLiveMap('my-agent')
        live.client = FakeClient()
        state = read_state(memory.read)
        live.update(state.map_id, state.x, state.y, party=state.party, badges=state.badges)
        self.assertEqual(live.client.sent[0][2]['party'], [387, 396])


if __name__ == '__main__':
    unittest.main()
