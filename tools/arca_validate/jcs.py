# SPDX-License-Identifier: Apache-2.0
"""JSON Canonicalization Scheme (RFC 8785), standard library only.

canonicalize(value) returns the canonical UTF-8 bytes of a JSON value as parsed by json.loads.
"""
from __future__ import annotations

import hashlib
import math
from decimal import Decimal

_ESCAPES = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t"}
_MAX_SAFE_INT = 2**53


class CanonicalizationError(ValueError):
    pass


def _string(s: str) -> str:
    out = ['"']
    for ch in s:
        if ch in _ESCAPES:
            out.append(_ESCAPES[ch])
        elif ord(ch) < 0x20:
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _number(x: float) -> str:
    """Serialize like ECMAScript Number.prototype.toString (RFC 8785 section 3.2.2.3)."""
    if math.isnan(x) or math.isinf(x):
        raise CanonicalizationError("NaN and Infinity are not valid JSON numbers")
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    # repr() yields the shortest digit string that round-trips, as ECMAScript requires.
    _, digits, exp = Decimal(repr(abs(x))).as_tuple()
    s = "".join(map(str, digits)).rstrip("0") or "0"
    n = len(digits) + exp  # position of the decimal point relative to the digit string
    k = len(s)
    if k <= n <= 21:
        body = s + "0" * (n - k)
    elif 0 < n <= 21:
        body = s[:n] + "." + s[n:]
    elif -6 < n <= 0:
        body = "0." + "0" * (-n) + s
    else:
        e = n - 1
        mantissa = s if k == 1 else s[0] + "." + s[1:]
        body = f"{mantissa}e{'+' if e >= 0 else '-'}{abs(e)}"
    return sign + body


def _serialize(v, out: list) -> None:
    if v is None:
        out.append("null")
    elif v is True:
        out.append("true")
    elif v is False:
        out.append("false")
    elif isinstance(v, int):
        out.append(str(v) if abs(v) <= _MAX_SAFE_INT else _number(float(v)))
    elif isinstance(v, float):
        out.append(_number(v))
    elif isinstance(v, str):
        out.append(_string(v))
    elif isinstance(v, (list, tuple)):
        out.append("[")
        for i, item in enumerate(v):
            if i:
                out.append(",")
            _serialize(item, out)
        out.append("]")
    elif isinstance(v, dict):
        if not all(isinstance(k, str) for k in v):
            raise CanonicalizationError("object keys must be strings")
        out.append("{")
        # Keys are sorted by their UTF-16 code units (RFC 8785 section 3.2.3).
        for i, key in enumerate(sorted(v, key=lambda k: k.encode("utf-16-be"))):
            if i:
                out.append(",")
            out.append(_string(key))
            out.append(":")
            _serialize(v[key], out)
        out.append("}")
    else:
        raise CanonicalizationError(f"not a JSON value: {type(v).__name__}")


def canonicalize(value) -> bytes:
    out: list[str] = []
    _serialize(value, out)
    return "".join(out).encode("utf-8")


def sha256_hex(value) -> str:
    """SHA-256 over the canonical JSON of value, lowercase hex."""
    return hashlib.sha256(canonicalize(value)).hexdigest()
