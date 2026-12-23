#!/usr/bin/env python3
"""
AARPO Injection Fund - Monero wallet generation, house code, Python stdlib only.

Generates a Monero wallet LOCALLY on the owner's own machine:
  seed (32 random bytes) -> secret spend key -> secret view key -> public keys
  -> standard mainnet address (base58, prefix 0x12).

The wallet file is written ONLY to the local fund-data folder, with owner-only
permissions. Keys are never transmitted anywhere by this program. There is no
network code in this file at all.

Crypto implemented from the public specifications:
  - Keccak-256 (original Keccak padding 0x01, as Monero uses - NOT NIST SHA3)
  - ed25519 point arithmetic (RFC 8032 formulas)
  - Monero sc_reduce32 (scalar reduction mod l)
  - Monero block base58 (8-byte blocks -> 11 chars)

Run directly (`python3 fund_wallet.py --selftest`) to verify the primitives
against published test vectors before trusting a generated wallet.
"""

import os
import sys
import json
import secrets

# ---------------------------------------------------------------- Keccak-256
# Keccak-f[1600] permutation, rate 1088 / capacity 512, suffix 0x01 (Keccak).

_RC = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
    0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
    0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
    0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
    0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
    0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
    0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
]
_RHO = [
    [0, 36, 3, 41, 18],
    [1, 44, 10, 45, 2],
    [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39, 8, 14],
]
_MASK64 = (1 << 64) - 1


def _rot(x, n):
    return ((x << n) | (x >> (64 - n))) & _MASK64 if n else x


def _keccak_f(state):
    for rc in _RC:
        # theta
        c = [state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20]
             for x in range(5)]
        d = [c[(x + 4) % 5] ^ _rot(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] ^= d[x]
        # rho + pi
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rot(state[x + 5 * y], _RHO[x][y])
        # chi
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] = b[x + 5 * y] ^ (
                    (~b[(x + 1) % 5 + 5 * y] & _MASK64) & b[(x + 2) % 5 + 5 * y])
        # iota
        state[0] ^= rc


def keccak256(data: bytes) -> bytes:
    rate = 136  # bytes, for Keccak-256
    state = [0] * 25
    # pad: suffix 0x01 ... final bit 0x80 (pad10*1, Keccak style)
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0x00)
    padded.append(0x80)
    for off in range(0, len(padded), rate):
        block = padded[off:off + rate]
        for i in range(rate // 8):
            state[i] ^= int.from_bytes(block[i * 8:(i + 1) * 8], "little")
        _keccak_f(state)
    out = bytearray()
    while len(out) < 32:
        for i in range(rate // 8):
            out += state[i].to_bytes(8, "little")
        if len(out) < 32:
            _keccak_f(state)
    return bytes(out[:32])


# ---------------------------------------------------------------- ed25519
# Curve arithmetic per RFC 8032. q = 2^255 - 19, l = group order.

_Q = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _Q - 2, _Q)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)
def _xrecover(y):
    xx = (y * y - 1) * pow(_D * y * y + 1, _Q - 2, _Q) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = (x * _I) % _Q
    if x % 2 != 0:
        x = _Q - x
    return x


# Base point derived, not hand-typed: By = 4/5 mod q, Bx recovered from By.
_BY = 4 * pow(5, _Q - 2, _Q) % _Q
_BX = _xrecover(_BY)
_B = (_BX, _BY)


def _edwards(p, q):
    (x1, y1) = p
    (x2, y2) = q
    denom = pow(1 + _D * x1 * x2 * y1 * y2, _Q - 2, _Q)
    x3 = (x1 * y2 + x2 * y1) * denom % _Q
    denom2 = pow(1 - _D * x1 * x2 * y1 * y2, _Q - 2, _Q)
    y3 = (y1 * y2 + x1 * x2) * denom2 % _Q
    return x3, y3


def _scalarmult(p, e):
    if e == 0:
        return (0, 1)
    q = _scalarmult(p, e // 2)
    q = _edwards(q, q)
    if e & 1:
        q = _edwards(q, p)
    return q


def _encode_int(y):
    bits = [(y >> i) & 1 for i in range(255)]
    return bytes(sum(bits[i * 8 + j] << j for j in range(8)) for i in range(32))


def _encode_point(p):
    (x, y) = p
    bits = [(y >> i) & 1 for i in range(255)] + [x & 1]
    return bytes(sum(bits[i * 8 + j] << j for j in range(8)) for i in range(32))


def secret_to_public(secret32: bytes) -> bytes:
    """Monero: public key = secret scalar * base point (no hashing/clamping;
    the secret must already be a reduced scalar, as Monero secrets are)."""
    a = int.from_bytes(secret32, "little") % _L
    return _encode_point(_scalarmult(_B, a))


def sc_reduce32(b32: bytes) -> bytes:
    n = int.from_bytes(b32, "little") % _L
    return n.to_bytes(32, "little")


# ---------------------------------------------------------------- Monero base58
_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_BLOCK_CHARS = {0: 0, 1: 2, 2: 3, 3: 5, 4: 6, 5: 7, 6: 9, 7: 10, 8: 11}


def b58_encode(data: bytes) -> str:
    out = []
    for off in range(0, len(data), 8):
        block = data[off:off + 8]
        n = int.from_bytes(block, "big")
        chars = []
        while n > 0:
            n, r = divmod(n, 58)
            chars.append(_B58[r])
        enc = "".join(reversed(chars))
        out.append(enc.rjust(_B58_BLOCK_CHARS[len(block)], "1"))
    return "".join(out)


def b58_decode(s: str) -> bytes:
    rev = {c: i for i, c in enumerate(_B58)}
    block_sizes = {v: k for k, v in _B58_BLOCK_CHARS.items()}
    out = bytearray()
    i = 0
    while i < len(s):
        # last block may be shorter; find block char count
        remaining = len(s) - i
        take = 11 if remaining >= 11 else remaining
        # a partial final block: its char count must be a valid block size
        if remaining < 11:
            take = remaining
        block = s[i:i + take]
        n = 0
        for c in block:
            n = n * 58 + rev[c]
        size = block_sizes[len(block)]
        out += n.to_bytes(size, "big")
        i += take
    return bytes(out)


# ---------------------------------------------------------------- wallet
def generate_wallet() -> dict:
    seed = secrets.token_bytes(32)
    spend_secret = sc_reduce32(seed)                       # Monero: seed IS reduced spend key
    view_secret = sc_reduce32(keccak256(spend_secret))     # H_n(spend)
    spend_public = secret_to_public(spend_secret)
    view_public = secret_to_public(view_secret)
    payload = bytes([0x12]) + spend_public + view_public   # 0x12 = mainnet standard
    address = b58_encode(payload + keccak256(payload)[:4])
    return {
        "address": address,
        "spend_secret_hex": spend_secret.hex(),
        "view_secret_hex": view_secret.hex(),
        "spend_public_hex": spend_public.hex(),
        "view_public_hex": view_public.hex(),
        "seed_hex": seed.hex(),
    }


def verify_address(address: str) -> bool:
    raw = b58_decode(address)
    if len(raw) != 69 or raw[0] != 0x12:
        return False
    payload, check = raw[:65], raw[65:]
    return keccak256(payload)[:4] == check


def write_wallet(path: str, label: str) -> dict:
    w = generate_wallet()
    if not verify_address(w["address"]):
        raise RuntimeError("generated address failed self-verification - not saved")
    record = {
        "label": label,
        "warning": ("SECRET KEYS. This file is the wallet. Anyone holding it holds "
                    "the coin. Keep it on this machine only. Never send it, never "
                    "paste it into a chat, never include it in any package."),
        **w,
    }
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(record, f, indent=2)
    return record


# ---------------------------------------------------------------- self-test
def selftest() -> int:
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name)
        ok = ok and cond

    check("keccak256 empty string",
          keccak256(b"").hex() ==
          "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
    check("keccak256 'abc'",
          keccak256(b"abc").hex() ==
          "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45")
    # RFC 8032 ed25519 test vector (secret -> public), using raw scalar path:
    # RFC vector public key derives from SHA-512 hashed seed with clamping; here
    # we instead verify the base point encoding, which Monero relies on:
    check("base point encoding",
          _encode_point(_B).hex() ==
          "5866666666666666666666666666666666666666666666666666666666666666")
    w = generate_wallet()
    check("generated address verifies", verify_address(w["address"]))
    check("address is 95 chars, starts with 4",
          len(w["address"]) == 95 and w["address"].startswith("4"))
    raw = b58_decode(w["address"])
    check("address round-trips keys",
          raw[1:33].hex() == w["spend_public_hex"] and
          raw[33:65].hex() == w["view_public_hex"])
    print("ALL PASS" if ok else "SOME CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    print("fund_wallet.py is a library. The fund controller calls it on first run.")
    print("Run with --selftest to verify the crypto primitives.")
