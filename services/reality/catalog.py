"""Built-in furniture, material and lighting catalog for Reality.

Furniture sizes are typical retail product dimensions in metres (W x H x D)
for a catalog placeholder. They describe the catalog item, never the user's
room. Placeholders render as simple proxy geometry until a real 3D model
(asset_id) is attached, for example from an object-generation provider.
"""

FURNITURE = {
    # id: (name, category, [width, height, depth], default material)
    "bed_king": ("King-size bed", "bed", [1.93, 1.10, 2.13], "oak_wood"),
    "bed_queen": ("Queen-size bed", "bed", [1.60, 1.05, 2.10], "oak_wood"),
    "bed_single": ("Single bed", "bed", [0.99, 0.95, 2.00], "oak_wood"),
    "nightstand": ("Nightstand", "storage", [0.50, 0.55, 0.40], "walnut_wood"),
    "wardrobe": ("Wardrobe", "storage", [1.80, 2.20, 0.60], "walnut_wood"),
    "dresser": ("Dresser", "storage", [1.40, 0.80, 0.50], "walnut_wood"),
    "sofa_3": ("Three-seat sofa", "seating", [2.20, 0.85, 0.95], "linen_beige"),
    "sofa_l": ("L-shaped sofa", "seating", [2.80, 0.85, 1.80], "linen_beige"),
    "armchair": ("Armchair", "seating", [0.85, 0.90, 0.85], "velvet_emerald"),
    "dining_chair": ("Dining chair", "seating", [0.45, 0.90, 0.52], "oak_wood"),
    "banquet_chair": ("Banquet chair", "seating", [0.45, 0.95, 0.50], "gold_metal"),
    "office_chair": ("Office chair", "seating", [0.65, 1.15, 0.65], "black_leather"),
    "coffee_table": ("Coffee table", "table", [1.20, 0.42, 0.60], "marble_white"),
    "dining_table_6": ("Dining table (6 seats)", "table", [1.80, 0.75, 0.90], "walnut_wood"),
    "round_table_10": ("Round banquet table (10 seats)", "table", [1.80, 0.75, 1.80], "linen_white"),
    "desk": ("Desk", "table", [1.40, 0.75, 0.70], "oak_wood"),
    "conference_table": ("Conference table", "table", [3.60, 0.75, 1.20], "walnut_wood"),
    "tv_unit": ("TV unit", "storage", [1.80, 0.50, 0.40], "walnut_wood"),
    "bookshelf": ("Bookshelf", "storage", [0.90, 2.00, 0.35], "oak_wood"),
    "rug_large": ("Large rug", "decor", [2.40, 0.01, 3.00], "wool_grey"),
    "plant_tall": ("Tall plant", "decor", [0.60, 1.60, 0.60], "plant_green"),
    "floor_lamp": ("Floor lamp", "lighting", [0.40, 1.60, 0.40], "brass_metal"),
    "chandelier_crystal": ("Crystal chandelier", "lighting", [1.00, 1.20, 1.00], "crystal_glass"),
    "pendant_light": ("Pendant light", "lighting", [0.40, 0.60, 0.40], "brass_metal"),
    "reception_desk": ("Reception desk", "table", [2.40, 1.10, 0.80], "marble_white"),
    "stage_platform": ("Stage platform", "structure", [6.00, 0.60, 4.00], "velvet_burgundy"),
    "bar_counter": ("Bar counter", "table", [3.00, 1.10, 0.60], "walnut_wood"),
    # Kitchen, bathroom and living additions (models from the Kenney Furniture Kit)
    "fridge": ("Fridge", "kitchen", [0.70, 1.80, 0.70], "plaster_white"),
    "stove": ("Electric stove", "kitchen", [0.76, 0.90, 0.65], "black_leather"),
    "kitchen_sink": ("Kitchen sink unit", "kitchen", [0.80, 0.90, 0.60], "plaster_white"),
    "kitchen_cabinet": ("Kitchen base cabinet", "kitchen", [0.60, 0.90, 0.60], "oak_wood"),
    "kitchen_upper_cabinet": ("Kitchen wall cabinet", "kitchen", [0.60, 0.70, 0.35], "oak_wood"),
    "bar_stool": ("Bar stool", "seating", [0.40, 0.75, 0.40], "black_leather"),
    "bathtub": ("Bathtub", "bathroom", [1.70, 0.60, 0.75], "plaster_white"),
    "toilet": ("Toilet", "bathroom", [0.40, 0.80, 0.70], "plaster_white"),
    "shower": ("Shower", "bathroom", [0.90, 2.10, 0.90], "crystal_glass"),
    "bathroom_sink": ("Bathroom sink", "bathroom", [0.60, 0.85, 0.45], "plaster_white"),
    "washer": ("Washing machine", "appliance", [0.60, 0.85, 0.60], "plaster_white"),
    "tv_modern": ("Television", "appliance", [1.25, 0.80, 0.25], "black_leather"),
    "side_table": ("Side table", "table", [0.50, 0.55, 0.50], "oak_wood"),
    "ottoman": ("Ottoman", "seating", [0.80, 0.42, 0.80], "linen_beige"),
    "lounge_design_sofa": ("Designer sofa", "seating", [2.00, 0.80, 0.90], "velvet_emerald"),
}

# Real 3D models for catalog items: Kenney Furniture Kit 2.0, CC0 (public domain),
# stored in static/reality/models/kenney-furniture/ with its License.txt.
# Each model is scaled to fit the item's catalog size exactly, so sizes stay honest.
# Items without an entry render as a proportioned box.
MODEL_BASE_URL = "/static/reality/models/kenney-furniture/"
CATALOG_MODELS = {
    "bed_king": "bedDouble.glb", "bed_queen": "bedDouble.glb", "bed_single": "bedSingle.glb",
    "nightstand": "cabinetBedDrawerTable.glb", "wardrobe": "bookcaseClosedDoors.glb",
    "dresser": "cabinetBedDrawer.glb", "sofa_3": "loungeSofa.glb", "sofa_l": "loungeSofaCorner.glb",
    "armchair": "loungeChair.glb", "dining_chair": "chair.glb", "banquet_chair": "chairCushion.glb",
    "office_chair": "chairDesk.glb", "coffee_table": "tableCoffee.glb", "dining_table_6": "table.glb",
    "round_table_10": "tableRound.glb", "desk": "desk.glb", "conference_table": "tableCross.glb",
    "tv_unit": "cabinetTelevision.glb", "bookshelf": "bookcaseOpen.glb", "rug_large": "rugRectangle.glb",
    "plant_tall": "pottedPlant.glb", "floor_lamp": "lampRoundFloor.glb", "pendant_light": "lampSquareCeiling.glb",
    "reception_desk": "deskCorner.glb", "bar_counter": "kitchenBar.glb",
    "fridge": "kitchenFridgeLarge.glb", "stove": "kitchenStoveElectric.glb", "kitchen_sink": "kitchenSink.glb",
    "kitchen_cabinet": "kitchenCabinetDrawer.glb", "kitchen_upper_cabinet": "kitchenCabinetUpper.glb",
    "bar_stool": "stoolBar.glb", "bathtub": "bathtub.glb", "toilet": "toilet.glb", "shower": "shower.glb",
    "bathroom_sink": "bathroomSink.glb", "washer": "washer.glb", "tv_modern": "televisionModern.glb",
    "side_table": "sideTable.glb", "ottoman": "loungeSofaOttoman.glb", "lounge_design_sofa": "loungeDesignSofa.glb",
}

MATERIALS = {
    # id: name, color, roughness, metalness
    "marble_white": ("Polished white marble", "#F2F1EC", 0.15, 0.0),
    "marble_black": ("Black marble", "#1E1E20", 0.15, 0.0),
    "oak_wood": ("Natural oak", "#B8875A", 0.55, 0.0),
    "walnut_wood": ("Walnut", "#5C3B24", 0.5, 0.0),
    "concrete": ("Polished concrete", "#9A9A96", 0.7, 0.0),
    "linen_beige": ("Beige linen", "#D8CBB4", 0.9, 0.0),
    "linen_white": ("White linen", "#F5F3EE", 0.9, 0.0),
    "velvet_emerald": ("Emerald velvet", "#1F5A45", 0.8, 0.0),
    "velvet_burgundy": ("Burgundy velvet", "#6B1E2C", 0.8, 0.0),
    "black_leather": ("Black leather", "#1B1B1B", 0.45, 0.0),
    "wool_grey": ("Grey wool", "#8D8C88", 0.95, 0.0),
    "gold_metal": ("Brushed gold", "#C9A24A", 0.3, 1.0),
    "brass_metal": ("Brass", "#B5924C", 0.35, 1.0),
    "crystal_glass": ("Crystal glass", "#E8F1F7", 0.05, 0.0),
    "plant_green": ("Foliage", "#3E6B35", 0.8, 0.0),
    "plaster_white": ("Warm white plaster", "#F1EDE6", 0.85, 0.0),
    "paint_greige": ("Greige paint", "#CFC6BA", 0.85, 0.0),
    "paint_navy": ("Navy paint", "#24324A", 0.85, 0.0),
    "tile_terrazzo": ("Terrazzo", "#E3DDD3", 0.4, 0.0),
    "carpet_charcoal": ("Charcoal carpet", "#3A3A3C", 0.95, 0.0),
}

SPACE_TYPES = [
    "bedroom", "living_room", "kitchen", "office", "restaurant", "hotel_room",
    "hotel_lobby", "marriage_hall", "showroom", "other",
]


def furniture_item(catalog_id):
    entry = FURNITURE.get(catalog_id)
    if not entry:
        return None
    name, category, size, material = entry
    model = CATALOG_MODELS.get(catalog_id)
    return {"catalog_id": catalog_id, "name": name, "category": category,
            "size": list(size), "material": material,
            "model_url": MODEL_BASE_URL + model if model else None}


def material_preset(material_id):
    entry = MATERIALS.get(material_id)
    if not entry:
        return None
    name, color, roughness, metalness = entry
    return {"name": name, "color": color, "roughness": roughness,
            "metalness": metalness, "preset": material_id}


def public_catalog():
    return {
        "furniture": [furniture_item(k) for k in FURNITURE],
        "materials": [{"id": k, **material_preset(k)} for k in MATERIALS],
        "space_types": SPACE_TYPES,
        "size_note": "Furniture sizes are typical catalog dimensions, not measurements of your space.",
        "models_credit": "Furniture models: Kenney Furniture Kit (CC0), www.kenney.nl",
    }
