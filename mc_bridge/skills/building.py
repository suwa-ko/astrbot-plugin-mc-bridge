"""Modular skill mixin extracted from VanillaSkills."""
from __future__ import annotations

import asyncio
import base64
import inspect
import json
import math
import re
import time
from pathlib import Path

from .blueprint_nbt import NBTParseError, parse_structure_nbt

from .common import (
    ActionError,
    CROP_BLOCKS,
    CROP_SPECS,
    DEEP_ORE_LAYERS,
    DIGGABLE_GROUND,
    FOOD_NUTRITION,
    HUNTABLE,
    HUNT_ALIASES,
    LOG_SUFFIX,
    MAX_CELLS,
    ORE_ITEM_IDS,
    ORE_QUERIES,
    PLANK_IDS,
    RAW_FOOD_COOKING,
    RESOURCE_ALIASES,
    STONE_IDS,
    SkillError,
    TOOL_SUFFIXES,
    TOOL_TIER_RANK,
    _matches_resource,
    _num,
    _position,
    parse_transfer_items,
    tool_rank,
)
from ...farm_memory import FarmMemory


class BuildingMixin:
    async def build(self, pattern="line", material="minecraft:cobblestone", x=0, y=64, z=0, length=4, width=1, height=1, direction="east", skip_positions=None):
        pattern = str(pattern or "line").strip().lower()
        material = str(material or "").strip()
        if ":" not in material:
            material = "minecraft:" + material
        if pattern not in {"line", "wall", "floor", "pillar", "box"}:
            raise SkillError("pattern 只能是 line/wall/floor/pillar/box")
        direction = str(direction or "east").strip().lower()
        dx, dz = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}.get(direction, (1, 0))
        length = max(1, min(16, int(length)))
        width = max(1, min(16, int(width)))
        height = max(1, min(8, int(height)))
        skip = set()
        for item in (skip_positions or []):
            if isinstance(item, (list, tuple)) and len(item) >= 3:
                try:
                    skip.add((int(item[0]), int(item[1]), int(item[2])))
                except (TypeError, ValueError):
                    continue
        positions = []
        if pattern == "line":
            positions = [(int(x) + dx * i, int(y), int(z) + dz * i) for i in range(length)]
        elif pattern == "pillar":
            positions = [(int(x), int(y) + i, int(z)) for i in range(height)]
        elif pattern == "wall":
            positions = [(int(x) + dx * i, int(y) + j, int(z) + dz * i) for i in range(length) for j in range(height)]
        elif pattern == "floor":
            positions = [(int(x) + i, int(y), int(z) + j) for i in range(length) for j in range(width)]
        elif pattern == "box":
            for i in range(length):
                for j in range(height):
                    positions.extend([(int(x) + dx * i, int(y) + j, int(z) + dz * i)])
            for side in (-1, 1):
                for i in range(1, width - 1):
                    for j in range(height):
                        positions.append((int(x) + dx * i - dz * side, int(y) + j, int(z) + dz * i + dx * side))
        positions = list(dict.fromkeys(positions))
        total_positions = len(positions)
        positions = [position for position in positions if position not in skip]
        if len(positions) > 64:
            raise SkillError("单次建造最多64格")
        if await self._count(material) < len(positions):
            raise SkillError(f"材料不足：需要 {len(positions)} 个 {material}")
        dimension = ""
        try:
            dimension = str((await self.status()).get("dimension") or "")
        except Exception:
            pass
        placed, errors = 0, []
        placed_positions = [list(position) for position in skip]
        try:
            for px, py, pz in positions:
                try:
                    await self._run("place_at", {"x": px, "y": py, "z": pz, "item": material}, seconds=8)
                    placed += 1
                    placed_positions.append([px, py, pz])
                    self._mark("build", "building", len(placed_positions), total_positions,
                               {"positions": placed_positions[-64:]})
                except Exception as exc:
                    errors.append({"x": px, "y": py, "z": pz, "error": str(exc)})
                    if len(errors) >= 4:
                        break
        finally:
            if placed_positions:
                xs = [position[0] for position in placed_positions]
                ys = [position[1] for position in placed_positions]
                zs = [position[2] for position in placed_positions]
                try:
                    self.plugin._register_build_region(
                        f"build-{pattern}-{min(xs)}-{min(ys)}-{min(zs)}",
                        (min(xs), min(ys), min(zs)),
                        (max(xs), max(ys), max(zs)),
                        dimension=dimension,
                    )
                except Exception:
                    pass
        return {"skill": "build", "pattern": pattern, "material": material,
                "requested": total_positions, "already_placed": len(skip),
                "placed": placed, "errors": errors}

    @staticmethod
    def _parse_blueprint_spec(spec, origin_x: int, origin_y: int, origin_z: int) -> list[tuple[int, int, int, str]]:
        """Parse either {blocks:[{x,y,z,item}]} or {palette:{}, layers:[[...]]} into absolute (x,y,z,item)."""
        if isinstance(spec, str):
            text = spec.strip()
            if not text:
                raise SkillError("蓝图内容为空")
            try:
                spec = json.loads(text)
            except json.JSONDecodeError as exc:
                raise SkillError("蓝图 JSON 格式无效：" + str(exc)) from exc
        if not isinstance(spec, dict):
            raise SkillError("蓝图必须是 JSON 对象")
        cells: dict[tuple[int, int, int], str] = {}
        if isinstance(spec.get("blocks"), list):
            for row in spec["blocks"]:
                if not isinstance(row, dict):
                    continue
                item = str(row.get("item") or row.get("block") or "").strip()
                if not item or item in {"air", "minecraft:air"}:
                    continue
                if ":" not in item:
                    item = "minecraft:" + item
                try:
                    bx = origin_x + int(row.get("x", 0))
                    by = origin_y + int(row.get("y", 0))
                    bz = origin_z + int(row.get("z", 0))
                except (TypeError, ValueError):
                    continue
                cells[(bx, by, bz)] = item
        elif isinstance(spec.get("layers"), list):
            palette = spec.get("palette") or {}
            if not isinstance(palette, dict):
                raise SkillError("蓝图 palette 必须是字典")
            for dy, layer in enumerate(spec["layers"]):
                if not isinstance(layer, list):
                    continue
                for dz, row_str in enumerate(layer):
                    if not isinstance(row_str, str):
                        continue
                    for dx, ch in enumerate(row_str):
                        item = str(palette.get(ch) or "").strip()
                        if not item or item in {"air", "minecraft:air"}:
                            continue
                        if ":" not in item:
                            item = "minecraft:" + item
                        cells[(origin_x + dx, origin_y + dy, origin_z + dz)] = item
        else:
            raise SkillError("蓝图必须包含 blocks 或 layers 字段")
        if not cells:
            raise SkillError("蓝图不包含任何可放置方块")
        if len(cells) > 256:
            raise SkillError(f"单次蓝图建造最多 256 格（当前 {len(cells)} 格）")
        # Sort bottom-up by Y, then Z, then X for stable layer-by-layer building.
        return [
            (px, py, pz, item)
            for (px, py, pz), item in sorted(cells.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0]))
        ]

    async def _pick_scaffold_item(self, status, reserved: dict[str, int]) -> str:
        """Pick a temporary scaffolding block that does not consume reserved blueprint materials."""
        for candidate in ("minecraft:scaffolding", "minecraft:dirt", "minecraft:netherrack", "minecraft:cobblestone"):
            have = self.item_count(status, candidate)
            need = int(reserved.get(candidate, 0))
            if have - need >= 2:
                return candidate
        return ""

    async def _raise_scaffold_for_y(
        self,
        target_y: int,
        reserved: dict[str, int],
        blueprint_coords: set[tuple[int, int, int]],
        scaffold_positions: list[tuple[int, int, int]],
    ) -> bool:
        """Pillar up with temporary scaffolding until target_y is within comfortable reach."""
        for _ in range(6):
            status = await self.status()
            cur = self._coords(status)
            if cur is None or target_y - cur[1] <= 3.2:
                return True
            item = await self._pick_scaffold_item(status, reserved)
            if not item:
                return False
            px, py, pz = int(math.floor(cur[0])), int(math.floor(cur[1])), int(math.floor(cur[2]))
            if (px, py, pz) in blueprint_coords:
                return False
            placed = False
            placer = getattr(self, "_place_underfoot", None)
            if callable(placer):
                placed = bool(await placer(item))
            if not placed:
                return False
            scaffold_positions.append((px, py, pz))
        return True

    async def _cleanup_scaffolding(
        self,
        scaffold_positions: list[tuple[int, int, int]],
        blueprint_coords: set[tuple[int, int, int]],
    ) -> int:
        """Remove temporary scaffolding blocks top-down without touching blueprint blocks."""
        removed = 0
        for sx, sy, sz in reversed(scaffold_positions):
            if (sx, sy, sz) in blueprint_coords:
                continue
            try:
                await self._run("mine_at", {"x": sx, "y": sy, "z": sz}, seconds=6)
                removed += 1
            except Exception:
                continue
        return removed

    async def build_blueprint(
        self,
        blueprint=None,
        x=None,
        y=None,
        z=None,
        name="",
        check_only=False,
        skip_positions=None,
        layers=None,
        palette=None,
        blocks=None,
        nbt_path="",
        nbt_base64="",
        use_scaffolding=True,
        verify_visual=False,
    ):
        """L2: Layer-by-layer structured blueprint builder (.json / .nbt) with scaffolding & visual verification."""
        status = await self.status()
        if x is None or y is None or z is None:
            cur = self._coords(status)
            if cur is None:
                origin_x, origin_y, origin_z = int(x or 0), int(y or 64), int(z or 0)
            else:
                origin_x = int(x) if x is not None else int(math.floor(cur[0])) + 2
                origin_y = int(y) if y is not None else int(math.floor(cur[1]))
                origin_z = int(z) if z is not None else int(math.floor(cur[2]))
        else:
            origin_x, origin_y, origin_z = int(x), int(y), int(z)

        spec = blueprint
        if spec is None and (layers is not None or blocks is not None):
            if blocks is not None:
                spec = {"blocks": blocks}
            else:
                spec = {"layers": layers, "palette": palette or {}}

        bp_name = re.sub(r"[^a-zA-Z0-9_-]", "", str(name or "").strip())[:40]
        nbt_bytes: bytes | None = None
        source_format = "json"

        if str(nbt_base64 or "").strip():
            try:
                nbt_bytes = base64.b64decode(str(nbt_base64).strip())
            except Exception as exc:
                raise SkillError("nbt_base64 解码失败：" + str(exc)) from exc
            source_format = "nbt"
        elif str(nbt_path or "").strip():
            candidate = Path(str(nbt_path).strip())
            if not candidate.is_file() or candidate.suffix.lower() != ".nbt":
                raise SkillError(f"找不到有效的 .nbt 蓝图文件：{nbt_path}")
            nbt_bytes = candidate.read_bytes()
            source_format = "nbt"
        elif spec is None and bp_name:
            data_dir = None
            getter = getattr(self.plugin, "_plugin_data_dir", None)
            if callable(getter):
                data_dir = Path(getter())
            if data_dir is not None:
                nbt_file = data_dir / "blueprints" / f"{bp_name}.nbt"
                json_file = data_dir / "blueprints" / f"{bp_name}.json"
                if nbt_file.is_file():
                    nbt_bytes = nbt_file.read_bytes()
                    source_format = "nbt"
                elif json_file.is_file():
                    spec = json_file.read_text(encoding="utf-8")

        if nbt_bytes is not None:
            try:
                parsed_blocks = parse_structure_nbt(nbt_bytes, origin_x, origin_y, origin_z)
            except NBTParseError as exc:
                raise SkillError(str(exc)) from exc
        elif spec is not None:
            parsed_blocks = self._parse_blueprint_spec(spec, origin_x, origin_y, origin_z)
        else:
            raise SkillError("build_blueprint 需要提供 blueprint/layers/blocks、nbt_path/nbt_base64 或已存在的蓝图 name")

        skip = set()
        for item in (skip_positions or []):
            if isinstance(item, (list, tuple)) and len(item) >= 3:
                try:
                    skip.add((int(item[0]), int(item[1]), int(item[2])))
                except (TypeError, ValueError):
                    continue
        total_blocks = len(parsed_blocks)
        todo = [row for row in parsed_blocks if (row[0], row[1], row[2]) not in skip]
        required: dict[str, int] = {}
        for _px, _py, _pz, item in todo:
            required[item] = required.get(item, 0) + 1
        missing: dict[str, int] = {}
        for item, need in required.items():
            have = self.item_count(status, item)
            if have < need:
                missing[item] = need - have
        if check_only:
            return {
                "skill": "build_blueprint",
                "name": bp_name or "inline",
                "format": source_format,
                "origin": [origin_x, origin_y, origin_z],
                "check_only": True,
                "total_blocks": total_blocks,
                "remaining_blocks": len(todo),
                "materials_required": required,
                "materials_missing": missing,
                "ready": not missing,
                "goal_outcome": "fulfilled",
            }
        if missing:
            detail = "、".join(f"{k} 缺 {v}" for k, v in missing.items())
            raise SkillError("蓝图材料不足：" + detail)

        dimension = str(status.get("dimension") or "")
        placed = 0
        errors = []
        placed_positions = [list(pos) for pos in skip]
        blueprint_coords = {(px, py, pz) for px, py, pz, _ in parsed_blocks}
        scaffold_positions: list[tuple[int, int, int]] = []
        scaffold_removed = 0
        remaining_materials = dict(required)
        try:
            for px, py, pz, item in todo:
                cur = self._coords(await self.status())
                if use_scaffolding and cur is not None and py - cur[1] > 3.2:
                    await self._raise_scaffold_for_y(py, remaining_materials, blueprint_coords, scaffold_positions)
                    cur = self._coords(await self.status())
                if cur is not None and math.dist(cur, (float(px) + 0.5, float(py) + 0.5, float(pz) + 0.5)) > 4.2:
                    await self.plugin._approach_target(px, py, pz, seconds=12, reach=3.5, allow_break=False)
                try:
                    await self._run("place_at", {"x": px, "y": py, "z": pz, "item": item}, seconds=8)
                    placed += 1
                    remaining_materials[item] = max(0, remaining_materials.get(item, 1) - 1)
                    placed_positions.append([px, py, pz])
                    self._mark(
                        "build_blueprint",
                        "building",
                        len(placed_positions),
                        total_blocks,
                        {"positions": placed_positions[-64:], "name": bp_name or "inline"},
                    )
                except Exception as exc:
                    errors.append({"x": px, "y": py, "z": pz, "item": item, "error": str(exc)})
                    if len(errors) >= 6:
                        break
        finally:
            if scaffold_positions:
                scaffold_removed = await self._cleanup_scaffolding(scaffold_positions, blueprint_coords)
            if placed_positions:
                xs = [p[0] for p in placed_positions]
                ys = [p[1] for p in placed_positions]
                zs = [p[2] for p in placed_positions]
                try:
                    self.plugin._register_build_region(
                        f"blueprint-{bp_name or 'inline'}-{min(xs)}-{min(ys)}-{min(zs)}",
                        (min(xs), min(ys), min(zs)),
                        (max(xs), max(ys), max(zs)),
                        dimension=dimension,
                    )
                except Exception:
                    pass

        visual_verification = None
        if verify_visual and placed > 0:
            try:
                shot = await self._call("screenshot", {}, timeout=15)
                visual_verification = {
                    "captured": bool(shot and (shot.get("image") or shot.get("path") or shot.get("width"))),
                    "width": shot.get("width") if isinstance(shot, dict) else None,
                    "height": shot.get("height") if isinstance(shot, dict) else None,
                    "path": shot.get("path") if isinstance(shot, dict) else None,
                }
            except Exception as exc:
                visual_verification = {"captured": False, "error": str(exc)}

        result = {
            "skill": "build_blueprint",
            "name": bp_name or "inline",
            "format": source_format,
            "origin": [origin_x, origin_y, origin_z],
            "requested": total_blocks,
            "already_placed": len(skip),
            "placed": placed,
            "scaffolding_placed": len(scaffold_positions),
            "scaffolding_removed": scaffold_removed,
            "errors": errors,
            "goal_outcome": "fulfilled" if placed == len(todo) and not errors else ("partial" if placed > 0 else "unmet"),
        }
        if visual_verification is not None:
            result["visual_verification"] = visual_verification
        return result

    # -------------------------------------------------------------------- farm
