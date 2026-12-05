"""Block helpers and the colour palette used by the preview renderer."""
from __future__ import annotations

from litemapy import BlockState


def B(name: str, **props: str) -> BlockState:
    """Shorthand for creating a block state, namespacing automatically."""
    if ":" not in name:
        name = "minecraft:" + name
    return BlockState(name, **props)


def base_id(state: BlockState) -> str:
    return state.id.split(":", 1)[-1]


# Hand-tuned colours for the preview renderer. Keys are block ids without namespace.
COLORS: dict[str, str] = {
    # deepslate family
    "deepslate": "#4b4d53",
    "cobbled_deepslate": "#565961",
    "cobbled_deepslate_stairs": "#4f5156",
    "cobbled_deepslate_slab": "#4f5156",
    "cobbled_deepslate_wall": "#4b4d52",
    "polished_deepslate": "#45474f",
    "polished_deepslate_stairs": "#3a3c43",
    "polished_deepslate_slab": "#3a3c43",
    "deepslate_bricks": "#4d515c",
    "deepslate_brick_stairs": "#40424a",
    "deepslate_brick_slab": "#40424a",
    "deepslate_brick_wall": "#3c3e46",
    "deepslate_tiles": "#434753",
    "deepslate_tile_stairs": "#434753",
    "deepslate_tile_slab": "#434753",
    "deepslate_tile_wall": "#30323a",
    "chiseled_deepslate": "#3b3d45",
    "cracked_deepslate_bricks": "#46484f",
    "cracked_deepslate_tiles": "#3a3c44",
    "tuff": "#6c6d63",
    "tuff_bricks": "#63645b",
    "stone": "#7b7d80",
    "stone_bricks": "#727478",
    "stone_brick_stairs": "#727478",
    "stone_brick_slab": "#727478",
    "mossy_stone_bricks": "#68715f",
    "mossy_cobblestone": "#5f6b56",
    "cobblestone": "#7a7c80",
    "gravel": "#7b756c",
    "basalt": "#4d4e54",
    "smooth_basalt": "#484a50",
    "blackstone": "#2f2b31",
    "gilded_blackstone": "#3d332c",
    # dark oak family
    "dark_oak_log": "#4e3824",
    "dark_oak_planks": "#5a4026",
    "dark_oak_stairs": "#5a4026",
    "dark_oak_slab": "#5a4026",
    "dark_oak_fence": "#4a3420",
    "dark_oak_fence_gate": "#3a2815",
    "dark_oak_door": "#5e4227",
    "dark_oak_trapdoor": "#553d25",
    "dark_oak_pressure_plate": "#43301c",
    "dark_oak_button": "#43301c",
    "stripped_dark_oak_log": "#6b4c2e",
    "stripped_dark_oak_wood": "#523a23",
    "dark_oak_leaves": "#3a5130",
    # other wood
    "oak_log": "#5b472f",
    "oak_planks": "#6b5334",
    "oak_slab": "#6b5334",
    "oak_leaves": "#436b33",
    "spruce_planks": "#63502f",
    "spruce_log": "#3f3120",
    "spruce_leaves": "#2e4834",
    "birch_log": "#d7d1c0",
    "birch_planks": "#c8b787",
    "bookshelf": "#6d5030",
    "crafting_table": "#84643f",
    "barrel": "#7a5734",
    "chest": "#8a6636",
    "composter": "#6f4f2e",
    "beehive": "#b18a4f",
    "bee_nest": "#b18a4f",
    "hay_block": "#c9a13b",
    "scaffolding": "#b8913f",
    # plaster / light
    "white_terracotta": "#d9c7b5",
    "calcite": "#dcdad2",
    "smooth_quartz": "#e4e0d6",
    "bone_block": "#e0dcc2",
    "quartz_block": "#e6e2d8",
    # glass / water
    "glass": "#b9dce6",
    "glass_pane": "#ffcf87",
    "tinted_glass": "#3a3a40",
    "water": "#3968ad",
    # lights
    "lantern": "#e9a63e",
    "soul_lantern": "#6cc4c9",
    "campfire": "#8a6134",
    "soul_campfire": "#6aa9a9",
    "shroomlight": "#f2a43a",
    "glowstone": "#eac66a",
    "sea_lantern": "#cfe9e2",
    "jack_o_lantern": "#e39a3a",
    "torch": "#e9b055",
    "chain": "#5a5d64",
    "iron_bars": "#4f5359",
    "cauldron": "#41464c",
    "anvil": "#4a4d53",
    "smithing_table": "#3e4450",
    "smoker": "#4c4a44",
    "blast_furnace": "#4f4d47",
    # ground / greenery
    "moss_block": "#5f7d3c",
    "grass_block": "#6d9c47",
    "dirt": "#6d5840",
    "coarse_dirt": "#6a5942",
    "podzol": "#7b5430",
    "rooted_dirt": "#8a6b4d",
    "farmland": "#4f3a25",
    "moss_carpet": "#6c8a4a",
    "azalea_leaves": "#5a8540",
    "flowering_azalea_leaves": "#c98fae",
    "azalea": "#5d7a3b",
    "flowering_azalea": "#7d8b58",
    "pink_petals": "#e79ab8",
    # redstone
    "redstone_wire": "#b32020",
    "redstone_block": "#a51c1c",
    "redstone_lamp": "#6b4a2c",
    "repeater": "#9a9a9a",
    "comparator": "#a9a9a9",
    "observer": "#5b5650",
    "piston": "#8a7a5c",
    "sticky_piston": "#7f9b5a",
    "piston_head": "#a9906a",
    "lever": "#8a6a45",
    "stone_button": "#7d7f83",
    "note_block": "#5c4028",
    "tripwire_hook": "#8b8b8b",

    # industrial / concrete set
    "white_concrete": "#d5d9dc",
    "light_gray_concrete": "#8e9297",
    "gray_concrete": "#4a4c50",
    "black_concrete": "#1d1e21",
    "orange_concrete": "#e07721",
    "red_concrete": "#9a2f2b",
    "yellow_concrete": "#f0c02a",
    "blue_concrete": "#2f4b8f",
    "lime_concrete": "#5da335",
    "cyan_concrete": "#24798d",
    "iron_block": "#d5d7d9",
    "iron_door": "#c8cacd",
    "iron_trapdoor": "#c1c3c6",
    "iron_bars": "#5a5e64",
    "smooth_stone": "#8f8f8a",
    "smooth_stone_slab": "#a6a6a1",
    "polished_andesite": "#717377",
    "andesite": "#7f8185",
    "stone_brick_stairs": "#727478",
    "stone_brick_slab": "#727478",
    "chiseled_stone_bricks": "#6d6f73",
    "cracked_stone_bricks": "#6e7074",
    "mossy_stone_brick_stairs": "#68715f",
    "copper_block": "#c06e50",
    "exposed_copper": "#a3816e",
    "weathered_copper": "#6f9f8b",
    "oxidized_copper": "#4f9e84",
    "waxed_copper_block": "#bd6b4d",
    "cut_copper": "#bf6e50",
    "cut_copper_stairs": "#bf6e50",
    "cut_copper_slab": "#bf6e50",
    "lightning_rod": "#b2764f",
    "scaffolding": "#b8913f",
    "glass": "#b9dce6",
    "tinted_glass": "#3a3a40",
    "gray_stained_glass": "#4a4d54",
    "light_gray_stained_glass": "#9ba0a6",
    "red_stained_glass": "#8e2f2b",
    "yellow_stained_glass": "#d9b13f",
    "sea_lantern": "#cfe9e2",
    "end_rod": "#e9e3d3",
    "target": "#c9a97c",
    "daylight_detector": "#a89a7e",
    "hopper": "#4a4a4e",
    "cauldron": "#41464c",
    "lantern": "#e9a63e",
    "soul_lantern": "#6cc4c9",
    "blast_furnace": "#4f4d47",
    "barrel": "#7a5734",
    "crying_obsidian": "#3b1d55",
    "obsidian": "#221830",
    "magma_block": "#8a4318",
    "soul_sand": "#54413a",
    "soul_soil": "#4a3a33",
    "netherrack": "#6a3130",
    "basalt": "#4d4e54",
    "smooth_basalt": "#484a50",
    "polished_blackstone": "#33303a",
    "polished_blackstone_slab": "#33303a",
    "polished_blackstone_stairs": "#33303a",
    "blackstone": "#2f2b31",
    "gilded_blackstone": "#3d332c",
    "netherite_block": "#3b3436",
    "ancient_debris": "#5c3f34",
    "crying_obsidian": "#3b1d55",

    # 2026 drops (26.1 / 26.2 / 26.3)
    "red_shrub": "#a33b2c",
    "shelf_mushroom": "#c9a06a",
    "cyan_cushion": "#3a8f92",
    "pink_cushion": "#e09ab8",
    "yellow_cushion": "#d9b13f",
    "gray_wool_slab": "#5c5f66",
    "white_wool_slab": "#e2e0d8",
    "sulfur": "#d8c95a",
    "polished_sulfur": "#cbbd4e",
    "cinnabar": "#b03a3a",
    "polished_cinnabar": "#a53636",
    "poplar_planks": "#a9812f",
    "poplar_log": "#5d4a28",
    "red_poplar_leaves": "#b8503a",
    "orange_poplar_leaves": "#cf7c34",
    "yellow_poplar_leaves": "#cfae3f",
    "lily_pad": "#5a8f3c",
    "spore_blossom": "#d9819d",
    "short_grass": "#6f9a46",
    "fern": "#5b8a3c",
    "large_fern": "#577f38",
    "wheat": "#cfae4e",
    "beetroots": "#6f8f3a",
    "carrots": "#5e8f38",
    "potatoes": "#5e8f38",
    "pumpkin": "#c77a2c",
    "carved_pumpkin": "#c77a2c",
    "melon": "#7d9b3f",
    "brown_mushroom": "#a08a72",
    "red_mushroom": "#c8463c",
    "crimson_roots": "#8a3a55",
    "warped_roots": "#3f8a80",
    "poppy": "#c8483d",
    "oxeye_daisy": "#e8e5d8",
    "azure_bluet": "#dbe3d8",
    "dandelion": "#e3c33a",
    "torchflower": "#e8944a",
    "wither_rose": "#2f2b33",
    "lily_of_the_valley": "#e8ece0",
    "potted_fern": "#7a5a3c",
    "potted_poppy": "#8a5a44",
    "potted_red_mushroom": "#8a5a44",
    "potted_flowering_azalea_bush": "#7a5a3c",
    "flower_pot": "#a8643f",
    # fabric / interior
    "red_bed": "#8e2f3a",
    "white_bed": "#d9d6cd",
    "red_carpet": "#8e2f3a",
    "red_banner": "#a3303c",
    "banner": "#a3303c",
    "brown_carpet": "#5a3b28",
    "white_carpet": "#d9d6cd",
}

_ALPHA = {
    "glass": 110,
    "glass_pane": 120,
    "tinted_glass": 190,
    "water": 205,
    "lily_pad": 255,
}

_FALLBACK = (150, 150, 150)


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def color_of(state: BlockState) -> tuple[int, int, int, int]:
    """RGBA for a block state, falling back to a neutral grey."""
    bid = base_id(state)
    hex_color = COLORS.get(bid)
    if hex_color is None:
        # try family fallbacks (e.g. unknown stairs -> parent colour)
        for suffix in ("_stairs", "_slab", "_wall", "_fence", "_door", "_trapdoor", "_planks", "_log"):
            if bid.endswith(suffix):
                hex_color = COLORS.get(bid[: -len(suffix)] + ("_planks" if suffix in ("_stairs", "_slab") else ""))
                if hex_color:
                    break
    if hex_color is None:
        rgb = _FALLBACK
    else:
        rgb = hex_to_rgb(hex_color)
    alpha = _ALPHA.get(bid, 255)
    return (*rgb, alpha)


TRANSLUCENT_BLOCKS = set(_ALPHA) - {"lily_pad"}

WINDOW_GLOW = {"glass_pane": ("#ffbd6b", 0.55), "shroomlight": ("#ffb45a", 0.8)}

LIGHT_BLOCKS = {
    "lantern": ("#ffb45a", 1.0),
    "soul_lantern": ("#7fe0e6", 1.0),
    "campfire": ("#ff9a3c", 1.2),
    "soul_campfire": ("#6ad0d8", 1.2),
    "shroomlight": ("#ffae4a", 1.1),
    "glowstone": ("#ffd27a", 1.0),
    "sea_lantern": ("#c9f2ea", 0.9),
    "jack_o_lantern": ("#ff9a3a", 1.0),
    "torch": ("#ffb055", 0.9),
}

LEAVES = {"dark_oak_leaves", "oak_leaves", "azalea_leaves", "flowering_azalea_leaves", "spruce_leaves"}
SOFT_BLOCKS = LEAVES | {
    "moss_block",
    "grass_block",
    "azalea",
    "flowering_azalea",
    "short_grass",
    "fern",
    "pink_petals",
    "flowering_azalea_leaves",
}
