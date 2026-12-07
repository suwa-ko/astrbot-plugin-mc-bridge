"""Pure-Python Minecraft Structure Block (.nbt) parser (zero external dependencies)."""
from __future__ import annotations

import gzip
import io
import struct
from typing import Any

TAG_END = 0
TAG_BYTE = 1
TAG_SHORT = 2
TAG_INT = 3
TAG_LONG = 4
TAG_FLOAT = 5
TAG_DOUBLE = 6
TAG_BYTE_ARRAY = 7
TAG_STRING = 8
TAG_LIST = 9
TAG_COMPOUND = 10
TAG_INT_ARRAY = 11
TAG_LONG_ARRAY = 12

SKIP_BLOCKS = frozenset({
    "minecraft:air",
    "minecraft:cave_air",
    "minecraft:void_air",
    "minecraft:structure_void",
    "air",
})


class NBTParseError(ValueError):
    """Raised when an NBT structure payload cannot be parsed."""


def _read_exact(stream: io.BytesIO, n: int) -> bytes:
    data = stream.read(n)
    if len(data) != n:
        raise NBTParseError(f"NBT 数据截断：期望 {n} 字节，实际 {len(data)} 字节")
    return data


def _read_string(stream: io.BytesIO) -> str:
    length = struct.unpack(">H", _read_exact(stream, 2))[0]
    raw = _read_exact(stream, length)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise NBTParseError("NBT 字符串 UTF-8 解码失败") from exc


def _read_payload(stream: io.BytesIO, tag_type: int, depth: int = 0) -> Any:
    if depth > 64:
        raise NBTParseError("NBT 嵌套层数过深")
    if tag_type == TAG_BYTE:
        return struct.unpack(">b", _read_exact(stream, 1))[0]
    if tag_type == TAG_SHORT:
        return struct.unpack(">h", _read_exact(stream, 2))[0]
    if tag_type == TAG_INT:
        return struct.unpack(">i", _read_exact(stream, 4))[0]
    if tag_type == TAG_LONG:
        return struct.unpack(">q", _read_exact(stream, 8))[0]
    if tag_type == TAG_FLOAT:
        return struct.unpack(">f", _read_exact(stream, 4))[0]
    if tag_type == TAG_DOUBLE:
        return struct.unpack(">d", _read_exact(stream, 8))[0]
    if tag_type == TAG_BYTE_ARRAY:
        count = struct.unpack(">i", _read_exact(stream, 4))[0]
        if count < 0 or count > 10_000_000:
            raise NBTParseError(f"非法 ByteArray 长度：{count}")
        return list(_read_exact(stream, count))
    if tag_type == TAG_STRING:
        return _read_string(stream)
    if tag_type == TAG_LIST:
        elem_type = struct.unpack(">b", _read_exact(stream, 1))[0]
        count = struct.unpack(">i", _read_exact(stream, 4))[0]
        if count < 0 or count > 1_000_000:
            raise NBTParseError(f"非法 List 长度：{count}")
        return [_read_payload(stream, elem_type, depth + 1) for _ in range(count)]
    if tag_type == TAG_COMPOUND:
        obj: dict[str, Any] = {}
        while True:
            child_type = struct.unpack(">b", _read_exact(stream, 1))[0]
            if child_type == TAG_END:
                break
            name = _read_string(stream)
            obj[name] = _read_payload(stream, child_type, depth + 1)
        return obj
    if tag_type == TAG_INT_ARRAY:
        count = struct.unpack(">i", _read_exact(stream, 4))[0]
        if count < 0 or count > 1_000_000:
            raise NBTParseError(f"非法 IntArray 长度：{count}")
        return list(struct.unpack(f">{count}i", _read_exact(stream, count * 4)))
    if tag_type == TAG_LONG_ARRAY:
        count = struct.unpack(">i", _read_exact(stream, 4))[0]
        if count < 0 or count > 1_000_000:
            raise NBTParseError(f"非法 LongArray 长度：{count}")
        return list(struct.unpack(f">{count}q", _read_exact(stream, count * 8)))
    raise NBTParseError(f"未知 NBT Tag 类型：{tag_type}")


def parse_nbt_bytes(raw: bytes) -> dict[str, Any]:
    """Parse a gzipped or uncompressed Minecraft NBT binary into a Python dict."""
    if not raw:
        raise NBTParseError("NBT 数据为空")
    data = raw
    if len(raw) >= 2 and raw[0] == 0x1F and raw[1] == 0x8B:
        try:
            data = gzip.decompress(raw)
        except OSError as exc:
            raise NBTParseError("NBT gzip 解压失败：" + str(exc)) from exc
    stream = io.BytesIO(data)
    root_type = struct.unpack(">b", _read_exact(stream, 1))[0]
    if root_type != TAG_COMPOUND:
        raise NBTParseError(f"NBT 根节点必须是 Compound（实际 {root_type}）")
    _root_name = _read_string(stream)
    return _read_payload(stream, TAG_COMPOUND, depth=0)


def parse_structure_nbt(
    raw: bytes,
    origin_x: int,
    origin_y: int,
    origin_z: int,
    *,
    max_blocks: int = 256,
) -> list[tuple[int, int, int, str]]:
    """Convert a Minecraft Structure Block .nbt file into sorted (x, y, z, item_id) tuples."""
    root = parse_nbt_bytes(raw)
    palette = root.get("palette")
    blocks = root.get("blocks")
    if not isinstance(palette, list) or not isinstance(blocks, list):
        raise NBTParseError("NBT 结构文件缺少 palette 或 blocks 字段")
    palette_names: list[str] = []
    for entry in palette:
        if isinstance(entry, dict):
            palette_names.append(str(entry.get("Name") or "").strip())
        else:
            palette_names.append("")
    cells: dict[tuple[int, int, int], str] = {}
    for row in blocks:
        if not isinstance(row, dict):
            continue
        state_idx = row.get("state")
        pos = row.get("pos")
        if not isinstance(state_idx, int) or not (0 <= state_idx < len(palette_names)):
            continue
        if not isinstance(pos, list) or len(pos) < 3:
            continue
        item = palette_names[state_idx]
        if not item or item in SKIP_BLOCKS:
            continue
        if ":" not in item:
            item = "minecraft:" + item
        try:
            bx = int(origin_x) + int(pos[0])
            by = int(origin_y) + int(pos[1])
            bz = int(origin_z) + int(pos[2])
        except (TypeError, ValueError):
            continue
        cells[(bx, by, bz)] = item
    if not cells:
        raise NBTParseError("NBT 蓝图不包含任何可放置方块")
    if len(cells) > max_blocks:
        raise NBTParseError(f"单次蓝图建造最多 {max_blocks} 格（当前 {len(cells)} 格）")
    return [
        (px, py, pz, item)
        for (px, py, pz), item in sorted(cells.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0]))
    ]
