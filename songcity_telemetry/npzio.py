"""Minimal deterministic NumPy .npy/.npz writer for numeric frame arrays.

The project intentionally does not vendor NumPy. Files produced here follow the
NumPy v1.0 format and can be loaded by ``numpy.load`` when NumPy is available.
"""

from __future__ import annotations

import ast
import io
import struct
import zipfile
from pathlib import Path
from typing import Any

from .config import FRAME_ARRAYS


MATRIX_WIDTHS = {"mel": 64, "chroma": 12, "bands": 6}
INT_ARRAYS = {"onset_event"}


def _shape_and_flat(name: str, value: Any) -> tuple[tuple[int, ...], list[float | int]]:
    if name in MATRIX_WIDTHS:
        width = MATRIX_WIDTHS[name]
        rows = list(value)
        flat: list[float | int] = []
        for row in rows:
            if len(row) != width:
                raise ValueError(f"{name} row width {len(row)} != {width}")
            flat.extend(row)
        return (len(rows), width), flat
    values = list(value)
    return (len(values),), values


def _npy_bytes(name: str, value: Any) -> bytes:
    shape, flat = _shape_and_flat(name, value)
    if name in INT_ARRAYS:
        descr = "|u1"
        payload = bytes(max(0, min(255, int(x))) for x in flat)
    else:
        descr = "<f4"
        payload = struct.pack(f"<{len(flat)}f", *(float(x) for x in flat)) if flat else b""
    shape_repr = repr(shape)
    header_text = "{'descr': '%s', 'fortran_order': False, 'shape': %s, }" % (descr, shape_repr)
    magic = b"\x93NUMPY" + bytes((1, 0))
    # v1.0 header length field is uint16; total preamble+header must align to 16.
    preamble = len(magic) + 2
    pad = (16 - ((preamble + len(header_text) + 1) % 16)) % 16
    header = (header_text + " " * pad + "\n").encode("latin1")
    if len(header) > 65535:
        raise ValueError("NPY v1.0 header too large")
    return magic + struct.pack("<H", len(header)) + header + payload


def write_npz(path: str | Path, frames: dict[str, Any]) -> dict[str, tuple[int, ...]]:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shapes: dict[str, tuple[int, ...]] = {}
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
        for name in FRAME_ARRAYS:
            shape, _ = _shape_and_flat(name, frames[name])
            shapes[name] = shape
            info = zipfile.ZipInfo(f"{name}.npy", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, _npy_bytes(name, frames[name]))
    return shapes


def _read_npy_header(raw: bytes) -> tuple[dict[str, Any], int]:
    if not raw.startswith(b"\x93NUMPY\x01\x00"):
        raise ValueError("only NPY v1.0 is supported")
    header_len = struct.unpack("<H", raw[8:10])[0]
    start = 10
    end = start + header_len
    header = ast.literal_eval(raw[start:end].decode("latin1").strip())
    return header, end


def inspect_npz(path: str | Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    with zipfile.ZipFile(path, "r") as archive:
        for name in FRAME_ARRAYS:
            raw = archive.read(f"{name}.npy")
            header, offset = _read_npy_header(raw)
            result[name] = {
                "shape": tuple(header["shape"]),
                "dtype": header["descr"],
                "payload_bytes": len(raw) - offset,
            }
    return result
