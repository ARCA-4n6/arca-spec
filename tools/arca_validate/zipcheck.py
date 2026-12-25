# SPDX-License-Identifier: Apache-2.0
"""Reading the local file header of a ZIP entry (spec section 4, rule 5)."""
from __future__ import annotations

import struct
from dataclasses import dataclass

LOCAL_HEADER_SIG = b"PK\x03\x04"
LOCAL_HEADER_LEN = 30


@dataclass
class LocalHeader:
    name: str
    method: int
    compressed_size: int     # from the header; 0xFFFFFFFF means: see ZIP64 extra field
    uncompressed_size: int
    data_offset: int         # absolute offset of the entry data


class ZipHeaderError(ValueError):
    pass


def read_local_header(f, offset: int) -> LocalHeader:
    f.seek(offset)
    raw = f.read(LOCAL_HEADER_LEN)
    if len(raw) < LOCAL_HEADER_LEN or raw[:4] != LOCAL_HEADER_SIG:
        raise ZipHeaderError(f"no local file header at offset {offset}")
    (_sig, _ver, _flags, method, _time, _date, _crc, csize, usize, name_len, extra_len) = struct.unpack(
        "<4sHHHHHIIIHH", raw)
    name_bytes = f.read(name_len)
    extra = f.read(extra_len)
    if csize == 0xFFFFFFFF or usize == 0xFFFFFFFF:
        usize, csize = _zip64_sizes(extra, usize, csize)
    try:
        name = name_bytes.decode("ascii")
    except UnicodeDecodeError:
        name = name_bytes.decode("utf-8", "replace")
    return LocalHeader(name, method, csize, usize, offset + LOCAL_HEADER_LEN + name_len + extra_len)


def _zip64_sizes(extra: bytes, usize: int, csize: int) -> tuple[int, int]:
    i = 0
    while i + 4 <= len(extra):
        tag, size = struct.unpack("<HH", extra[i:i + 4])
        body = extra[i + 4:i + 4 + size]
        if tag == 0x0001:
            vals = list(struct.unpack(f"<{len(body) // 8}Q", body[:len(body) // 8 * 8]))
            if usize == 0xFFFFFFFF and vals:
                usize = vals.pop(0)
            if csize == 0xFFFFFFFF and vals:
                csize = vals.pop(0)
            break
        i += 4 + size
    return usize, csize
