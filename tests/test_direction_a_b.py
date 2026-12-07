"""Unit tests for v2.3.0: build_blueprint fix, Direction A (Base Manager & Mining Loop), Direction B (NBT + Scaffolding + Visual Check)."""
from __future__ import annotations

import base64
import gzip
import importlib
import io
import struct
import unittest

from test_base import m
from test_skills import FakePlugin

skills_mod = importlib.import_module(m.__name__ + ".skills")
nbt_mod = importlib.import_module(m.__name__ + ".mc_bridge.skills.blueprint_nbt")


def _encode_string(s: str) -> bytes:
    raw = s.encode("utf-8")
    return struct.pack(">H", len(raw)) + raw


def _build_minimal_structure_nbt(palette_names: list[str], block_rows: list[tuple[int, int, int, int]]) -> bytes:
    """Build a real gzipped Minecraft Structure Block .nbt binary in memory."""
    buf = io.BytesIO()
    # Root TAG_Compound("")
    buf.write(struct.pack(">b", nbt_mod.TAG_COMPOUND))
    buf.write(_encode_string(""))

    # palette: TAG_List of TAG_Compound
    buf.write(struct.pack(">b", nbt_mod.TAG_LIST))
    buf.write(_encode_string("palette"))
    buf.write(struct.pack(">bi", nbt_mod.TAG_COMPOUND, len(palette_names)))
    for name in palette_names:
        buf.write(struct.pack(">b", nbt_mod.TAG_STRING))
        buf.write(_encode_string("Name"))
        buf.write(_encode_string(name))
        buf.write(struct.pack(">b", nbt_mod.TAG_END))

    # blocks: TAG_List of TAG_Compound
    buf.write(struct.pack(">b", nbt_mod.TAG_LIST))
    buf.write(_encode_string("blocks"))
    buf.write(struct.pack(">bi", nbt_mod.TAG_COMPOUND, len(block_rows)))
    for bx, by, bz, state_idx in block_rows:
        # state: TAG_Int
        buf.write(struct.pack(">b", nbt_mod.TAG_INT))
        buf.write(_encode_string("state"))
        buf.write(struct.pack(">i", state_idx))
        # pos: TAG_List of TAG_Int (3)
        buf.write(struct.pack(">b", nbt_mod.TAG_LIST))
        buf.write(_encode_string("pos"))
        buf.write(struct.pack(">bi", nbt_mod.TAG_INT, 3))
        buf.write(struct.pack(">iii", bx, by, bz))
        buf.write(struct.pack(">b", nbt_mod.TAG_END))

    # End root compound
    buf.write(struct.pack(">b", nbt_mod.TAG_END))
    return gzip.compress(buf.getvalue())


class DirectionABTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_blueprint_registered_in_handlers_and_accepts_top_level_layers(self):
        plugin = FakePlugin()
        plugin.position = {"x": 10.0, "y": 64.0, "z": 20.0}
        plugin.inventory = [{"slot": 0, "id": "minecraft:cobblestone", "count": 16}]
        skills = skills_mod.VanillaSkills(plugin)
        self.assertIn("build_blueprint", skills.handlers())
        self.assertIn("stash_items", skills.handlers())
        self.assertIn("mine_ore_loop", skills.handlers())
        self.assertIn("base_routine", skills.handlers())

        result = await skills.run(
            "build_blueprint",
            {
                "layers": [["##", "##"]],
                "palette": {"#": "minecraft:cobblestone"},
                "check_only": True,
            },
        )
        self.assertEqual(result["skill"], "build_blueprint")
        self.assertTrue(result["check_only"])
        self.assertTrue(result["ready"])
        self.assertEqual(result["total_blocks"], 4)
        self.assertEqual(result["origin"], [12, 64, 20])
        self.assertEqual(result["materials_required"], {"minecraft:cobblestone": 4})

    async def test_nbt_blueprint_parser_and_visual_verification_and_scaffolding(self):
        nbt_bytes = _build_minimal_structure_nbt(
            ["minecraft:air", "minecraft:oak_planks", "minecraft:cobblestone"],
            [
                (0, 0, 0, 2),  # cobblestone at y=64
                (0, 5, 0, 1),  # oak_planks high at y=69 (triggers scaffolding!)
                (1, 0, 0, 0),  # air (must be skipped)
            ],
        )
        b64 = base64.b64encode(nbt_bytes).decode("ascii")

        plugin = FakePlugin()
        plugin.position = {"x": 0.0, "y": 64.0, "z": 0.0}
        plugin.inventory = [
            {"slot": 0, "id": "minecraft:cobblestone", "count": 8},
            {"slot": 1, "id": "minecraft:oak_planks", "count": 4},
            {"slot": 2, "id": "minecraft:dirt", "count": 16},
        ]
        skills = skills_mod.VanillaSkills(plugin)
        placed_calls = []
        mined_calls = []
        y_level = [64.0]

        async def fake_status():
            return {
                "position": {"x": 0.0, "y": y_level[0], "z": 0.0},
                "dimension": "minecraft:overworld",
                "inventory_items": [
                    {"slot": 0, "id": "minecraft:cobblestone", "count": 8},
                    {"slot": 1, "id": "minecraft:oak_planks", "count": 4},
                    {"slot": 2, "id": "minecraft:dirt", "count": 16},
                ],
            }

        async def fake_place_underfoot(item):
            y_level[0] += 1.0
            return True

        async def fake_run(action, params, seconds=8):
            if action == "place_at":
                placed_calls.append(dict(params))
                return {"ok": True}
            if action == "mine_at":
                mined_calls.append(dict(params))
                return {"ok": True}
            return {"ok": True}

        async def fake_call(action, params=None, timeout=15):
            if action == "screenshot":
                return {"width": 1280, "height": 720, "path": "/tmp/build.png"}
            return {}

        async def fake_approach(*args, **kwargs):
            return ""

        skills.status = fake_status
        skills._place_underfoot = fake_place_underfoot
        skills._run = fake_run
        skills._call = fake_call
        plugin._approach_target = fake_approach

        res = await skills.run(
            "build_blueprint",
            {
                "nbt_base64": b64,
                "x": 2,
                "y": 64,
                "z": 0,
                "use_scaffolding": True,
                "verify_visual": True,
            },
        )
        self.assertEqual(res["format"], "nbt")
        self.assertEqual(res["placed"], 2)
        self.assertEqual(res["goal_outcome"], "fulfilled")
        self.assertGreaterEqual(res["scaffolding_placed"], 1)
        self.assertEqual(res["scaffolding_removed"], res["scaffolding_placed"])
        self.assertTrue(res["visual_verification"]["captured"])
        self.assertEqual(res["visual_verification"]["width"], 1280)
        self.assertEqual(len(placed_calls), 2)
        self.assertEqual(len(mined_calls), res["scaffolding_placed"])

    async def test_stash_items_classifies_and_keeps_essentials(self):
        plugin = FakePlugin()
        plugin.position = {"x": 0.0, "y": 64.0, "z": 0.0}
        plugin.inventory = [
            {"slot": 0, "id": "minecraft:iron_pickaxe", "count": 1},
            {"slot": 1, "id": "minecraft:diamond", "count": 12},
            {"slot": 2, "id": "minecraft:cobblestone", "count": 100},
            {"slot": 3, "id": "minecraft:torch", "count": 20},
            {"slot": 4, "id": "minecraft:cooked_beef", "count": 10},
        ]
        skills = skills_mod.VanillaSkills(plugin)
        self.assertEqual(skills.classify_item_category("minecraft:diamond"), "ores")
        self.assertEqual(skills.classify_item_category("minecraft:cooked_beef"), "food")
        self.assertEqual(skills.classify_item_category("minecraft:cobblestone"), "building")
        self.assertEqual(skills.classify_item_category("minecraft:iron_pickaxe"), "tools")

        dry = await skills.run("stash_items", {"dry_run": True, "keep_cobble": 64, "keep_torches": 16, "keep_food_points": 24})
        self.assertTrue(dry["dry_run"])
        planned = dry["planned_by_category"]
        # Pickaxe must be kept, not stashed.
        self.assertNotIn("minecraft:iron_pickaxe", [m["item"] for ms in planned.values() for m in ms])
        # All 12 diamonds stashed under ores.
        self.assertEqual(planned["ores"], [{"item": "minecraft:diamond", "count": 12}])
        # 100 - 64 = 36 cobblestone stashed under building.
        self.assertEqual(planned["building"], [{"item": "minecraft:cobblestone", "count": 36}])
        # 20 - 16 = 4 excess torches stashed under tools.
        self.assertEqual(planned["tools"], [{"item": "minecraft:torch", "count": 4}])
        # Cooked beef is 8 nutrition -> keeps 3 (=24 points), stashes 7.
        self.assertEqual(planned["food"], [{"item": "minecraft:cooked_beef", "count": 7}])

    async def test_mine_ore_loop_orchestrates_multiple_cycles(self):
        plugin = FakePlugin()
        skills = skills_mod.VanillaSkills(plugin)
        calls = []
        mine_yields = [10, 12]

        async def fake_mine_ore(resource="diamond", count=1, max_seconds=600, return_home=False):
            calls.append(("mine_ore", resource, count))
            gained = mine_yields.pop(0) if mine_yields else 0
            return {"collected": gained}

        async def fake_return_home(reach=3.5):
            calls.append(("return_home",))
            return {"arrived": True}

        async def fake_stash_items(**kwargs):
            calls.append(("stash_items",))
            return {"stashed_total": 40}

        async def fake_resupply(**kwargs):
            calls.append(("resupply",))
            return {"ok": True}

        skills.mine_ore = fake_mine_ore
        skills.return_home = fake_return_home
        skills.stash_items = fake_stash_items
        skills.resupply = fake_resupply

        res = await skills.run(
            "mine_ore_loop",
            {"resource": "diamond", "count": 20, "max_cycles": 3, "stash_at_home": True, "resupply_between_cycles": True},
        )
        self.assertEqual(res["skill"], "mine_ore_loop")
        self.assertEqual(res["collected"], 22)
        self.assertEqual(res["cycles_completed"], 2)
        self.assertEqual(res["stashed"], 80)
        self.assertEqual(res["goal_outcome"], "fulfilled")
        self.assertTrue(res["returned_home"])
        self.assertIn(("resupply",), calls)

    async def test_base_routine_dry_run_and_execution(self):
        plugin = FakePlugin()
        plugin.position = {"x": 0.0, "y": 64.0, "z": 0.0}
        plugin.inventory = []
        skills = skills_mod.VanillaSkills(plugin)
        dry = await skills.run("base_routine", {"dry_run": True})
        self.assertEqual(dry["planned_steps"], ["harvest_crops", "stash_items", "sleep"])

        ran = []

        async def fake_farm(**kwargs):
            ran.append("farm")
            return {"harvested": 4}

        async def fake_stash(**kwargs):
            ran.append("stash")
            return {"stashed_total": 10}

        async def fake_sleep(**kwargs):
            ran.append("sleep")
            return {"slept": True}

        skills.farm = fake_farm
        skills.stash_items = fake_stash
        skills.find_and_sleep = fake_sleep

        res = await skills.run("base_routine", {})
        self.assertEqual(res["goal_outcome"], "fulfilled")
        self.assertEqual(ran, ["farm", "stash", "sleep"])
