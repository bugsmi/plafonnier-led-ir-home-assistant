#!/usr/bin/env python3
"""Génère / décode des codes IR NEC au format Tuya (base64) pour les émetteurs IR Tuya (ZS06, UFO-R11…).

Télécommande de plafonnier LED RGB avec haut-parleur Bluetooth : protocole NEC, adresse 0x00 / 0xFF.

Usage :
  python3 nec_tuya.py gen 0x46          # code Tuya pour la commande 0x46 (Marche/Arrêt)
  python3 nec_tuya.py gen power         # même chose, par nom de touche
  python3 nec_tuya.py decode <code>     # adresse et commande d'un code appris
  python3 nec_tuya.py list              # toutes les touches
"""
import base64, sys

ADDR = (0x00, 0xFF)
KEYS = {'power': 0x46, 'b+': 0x47, 'b-': 0x45, 'vol+': 0x40, 'vol-': 0x19,
        'prev': 0x07, 'play': 0x15, 'next': 0x09, 'rgb': 0x53, 'warm': 0x0C,
        'cool': 0x5E, 'mode': 0x18}
HDR, HDR_SP, MARK, S0, S1 = 9000, 4500, 560, 560, 1690


def tuya_decompress(data):
    out = bytearray(); i = 0
    while i < len(data):
        h = data[i]; i += 1; L = h >> 5
        if L == 0:
            n = h + 1; out += data[i:i + n]; i += n
        else:
            if L == 7: L += data[i]; i += 1
            d = ((h & 0x1f) << 8) + data[i] + 1; i += 1
            for _ in range(L + 2): out.append(out[-d])
    return bytes(out)


def tuya_compress(raw):
    """Blocs littéraux (sans compression) : accepté par les émetteurs Tuya."""
    out = bytearray()
    for i in range(0, len(raw), 32):
        chunk = raw[i:i + 32]; out.append(len(chunk) - 1); out += chunk
    return bytes(out)


def gen(cmd, addr=ADDR):
    data = [addr[0], addr[1], cmd, cmd ^ 0xFF]
    p = [HDR, HDR_SP]
    for byte in data:
        for k in range(8):
            p += [MARK, S1 if (byte >> k) & 1 else S0]
    p.append(MARK)
    raw = b''.join(x.to_bytes(2, 'little') for x in p)
    return base64.b64encode(tuya_compress(raw)).decode()


def decode(code):
    raw = tuya_decompress(base64.b64decode(code))
    p = [raw[i] | raw[i + 1] << 8 for i in range(0, len(raw) - 1, 2)]
    bits = ''.join('1' if x > 1000 else '0' for x in p[3:67:2])
    b = [int(bits[i:i + 8][::-1], 2) for i in range(0, 32, 8)]
    ok = b[2] ^ b[3] == 0xFF
    name = {v: k for k, v in KEYS.items()}.get(b[2], '?')
    return f"adresse {b[0]:02X} {b[1]:02X}  commande 0x{b[2]:02X} ({name})  {'OK' if ok else 'INVALIDE'}"


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    if sys.argv[1] == 'list':
        for k, v in KEYS.items(): print(f"{k:6s} 0x{v:02X}  {gen(v)}")
    elif sys.argv[1] == 'gen':
        a = sys.argv[2].lower(); print(gen(KEYS[a] if a in KEYS else int(a, 0)))
    elif sys.argv[1] == 'decode':
        print(decode(sys.argv[2]))
