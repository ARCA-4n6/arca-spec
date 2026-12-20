# SPDX-License-Identifier: Apache-2.0
"""Direct access to a stored ZIP entry via its local file header (spec section 4, rule 4)."""
from __future__ import annotations

import hashlib
import struct
import zlib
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


def hash_entry(f, header: LocalHeader, stored_length: int) -> tuple[str, int]:
    """SHA-256 and size of the entry content, reading stored_length bytes from the data offset."""
    f.seek(header.data_offset)
    h = hashlib.sha256()
    size = 0
    remaining = stored_length
    inflater = zlib.decompressobj(-15) if header.method == 8 else None
    if header.method not in (0, 8):
        raise ZipHeaderError(f"unsupported compression method {header.method}")
    while remaining > 0:
        chunk = f.read(min(1 << 20, remaining))
        if not chunk:
            raise ZipHeaderError("unexpected end of file")
        remaining -= len(chunk)
        if inflater:
            chunk = inflater.decompress(chunk)
        h.update(chunk)
        size += len(chunk)
    if inflater:
        tail = inflater.flush()
        h.update(tail)
        size += len(tail)
    return h.hexdigest(), size
