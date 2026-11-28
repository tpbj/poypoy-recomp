"""Read a PS1 memory-card image (.mcd, 128 KB) and show the Poy Poy save in it.

The game's save file is `BASLUS-00486PoyPoy`, one block.  Its first 0x200 bytes
are the buffer the save terminal builds at 0x800DEAFC (SaveTerm_State06_WriteFile):
  +0x000  "SC" header, title "Poy Poy" (Shift-JIS), icon
  +0x100  0x25 words copied from 0x800DAFE4: the two button layouts and options
  +0x194  6 words copied from 0x800DCCFC: the Cup profile
  +0x1FF  checksum byte over the first 0x1FF bytes
This module only reads; the bot never writes a card file.

  python3 -m bot.card completion/NN-name.mcd
"""
import struct
import sys

GLOVES = [
    "BOMB1", "KNIFE1", "SEEKER1", "CRUSH1", "HOP1", "THUNDER1", "CHASE1", "HUNTER1", "SHOUT1",
    "HURRICANE1", "HAIL1", "STAR1", "MAGIC1", "POISON1",
    "BOMB2", "KNIFE2", "SEEKER2", "CRUSH2", "HOP2", "THUNDER2", "CHASE2", "HUNTER2", "SHOUT2",
    "HURRICANE2", "HAIL2", "STAR2", "MAGIC2", "POISON2",
    "BOMB3", "KNIFE3", "SEEKER3", "CRUSH3", "HOP3", "THUNDER3", "CHASE3", "HUNTER3", "SHOUT3",
    "HURRICANE3", "HAIL3", "STAR3", "MAGIC3", "POISON3",
    "RAIL BOMB", "KILL KNIFE", "HOLY", "ACID RAIN", "ESCAPE", "FINGER RAY", "WIND ARROW", "GUARD",
    "EARTH", "TORNADO", "RED SHOCK", "STAR FORCE", "STEALTH", "BLACK BALL",
    "SUPER BOMB", "FLASH WALL", "HITMAN", "CRACKER", "GUARD HOP", "RAINBOW", "WAVE ARROW", "FALCON",
    "QUAKE", "TWISTER", "AURORA", "SPEED STAR", "GHOST", "DARK ZONE",
    "METEOR", "DWARF", "GIANT", "DEATH", "COMMON",
]
CLASSES = ["JUNIOR", "SENIOR", "MASTER", "KING"]
FILE_NAME = b"BASLUS-00486PoyPoy"


def decode_profile(p):
    """p: the 0x18 profile bytes (RAM 0x800DCCFC or save +0x194)."""
    money, w1 = struct.unpack_from("<II", p, 0)
    rows = struct.unpack_from("<6H", p, 6)
    ids = [r * 14 + b for r in range(6) for b in range(14) if rows[r] >> b & 1]
    return {"money": money, "money_shown": money * 1000, "class": CLASSES[w1 & 3], "word1": w1,
            "glove_ids": ids, "gloves": [GLOVES[i] if i < len(GLOVES) else "?%d" % i for i in ids],
            "owned_count_byte": p[0x14], "bytes": p.hex()}


def find_save(card):
    if len(card) != 131072 or card[:2] != b"MC":
        raise ValueError("not a 128 KB PS1 memory card image")
    for i in range(1, 16):
        e = card[i * 128:(i + 1) * 128]
        if e[0] == 0x51 and e[10:10 + len(FILE_NAME)] == FILE_NAME:
            return i
    return None


def read_save(path):
    card = open(path, "rb").read()
    blk = find_save(card)
    if blk is None:
        return None
    data = card[blk * 8192:blk * 8192 + 0x200]
    return {"block": blk, "magic": data[:2], "checksum_byte": data[0x1FF],
            "sum_1ff": sum(data[:0x1FF]) & 0xFF, "xor_1ff": _xor(data[:0x1FF]),
            "profile": decode_profile(data[0x194:0x194 + 0x18]), "raw": data}


def _xor(b):
    x = 0
    for v in b:
        x ^= v
    return x


if __name__ == "__main__":
    for path in sys.argv[1:]:
        s = read_save(path)
        if s is None:
            print(path, ": no Poy Poy save")
            continue
        p = s["profile"]
        print("%s: block %d  class %s  money $%d  gloves %d" %
              (path, s["block"], p["class"], p["money_shown"], len(p["glove_ids"])))
        print("  " + ", ".join(p["gloves"]))
        print("  checksum byte %02X (sum %02X, xor %02X)" % (s["checksum_byte"], s["sum_1ff"], s["xor_1ff"]))
