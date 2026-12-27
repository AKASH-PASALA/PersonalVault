"""Cryptographically secure password generator using Python's secrets module."""

from __future__ import annotations

import math
import secrets
import string
from dataclasses import dataclass

AMBIGUOUS_CHARS: str = "Il1O0"
SAFE_SYMBOLS: str = "!@#$%^&*()-_=+[]{};:,.?/"


@dataclass(frozen=True, slots=True)
class GeneratedPassword:
    """Generated password along with non-persistent entropy metadata."""

    password: str
    length: int
    entropy_bits: float
    strength: str


def _classify_strength(entropy_bits: float) -> str:
    if entropy_bits < 40:
        return "weak"
    if entropy_bits < 60:
        return "fair"
    if entropy_bits < 80:
        return "strong"
    return "very_strong"


def _filter_chars(chars: str, exclude_ambiguous: bool) -> str:
    if not exclude_ambiguous:
        return chars
    return "".join(ch for ch in chars if ch not in AMBIGUOUS_CHARS)


def generate_password(
    length: int = 20,
    *,
    include_uppercase: bool = True,
    include_lowercase: bool = True,
    include_digits: bool = True,
    include_symbols: bool = True,
    exclude_ambiguous: bool = False,
) -> GeneratedPassword:
    """Generate a CSPRNG-backed password meeting all requested character classes."""
    if length < 8 or length > 128:
        raise ValueError("Password length must be between 8 and 128 characters.")

    pools: list[str] = []
    if include_uppercase:
        pools.append(_filter_chars(string.ascii_uppercase, exclude_ambiguous))
    if include_lowercase:
        pools.append(_filter_chars(string.ascii_lowercase, exclude_ambiguous))
    if include_digits:
        pools.append(_filter_chars(string.digits, exclude_ambiguous))
    if include_symbols:
        pools.append(SAFE_SYMBOLS)

    pools = [pool for pool in pools if pool]
    if not pools:
        raise ValueError("At least one character type must be enabled.")

    alphabet = "".join(dict.fromkeys("".join(pools)))
    required_chars = [secrets.choice(pool) for pool in pools]
    remaining_count = length - len(required_chars)
    chars = required_chars + [secrets.choice(alphabet) for _ in range(remaining_count)]

    # Unbiased Fisher-Yates shuffle using secrets.randbelow.
    for idx in range(len(chars) - 1, 0, -1):
        swap_idx = secrets.randbelow(idx + 1)
        chars[idx], chars[swap_idx] = chars[swap_idx], chars[idx]

    password = "".join(chars)
    entropy_bits = round(length * math.log2(len(alphabet)), 2)
    return GeneratedPassword(
        password=password,
        length=length,
        entropy_bits=entropy_bits,
        strength=_classify_strength(entropy_bits),
    )
