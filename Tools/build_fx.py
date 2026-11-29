"""Fire and smoke for the Lanzhou map, built from the client's own effect rows.

Every fire and smoke actor in this level used to be a one-off edit saved inside the .umap: the
material graphs, the card mesh and the 43 actors had no source anywhere in the repo, so nothing
about them could be reproduced, tuned or reviewed. This script is that source. It is idempotent:
run it again and it rebuilds the material graphs in place (the actors keep pointing at the same
assets) and re-fits the existing actors by label instead of spawning duplicates.

Data: `moxiang-study/tables/map_objects.csv`, rows whose model ends in `.chr` - ten `fire.chr`
(brazier fires) and two `titan_smoke.chr`. The rows carry position and a scale, nothing else; the
flame sprite sheet and the cross-card layout are our reconstruction.

    # inside the editor
    import sys; sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
    import build_fx
    build_fx.run()                 # rebuild graphs + re-fit actors
    build_fx.run(fire_emissive=3)  # same, with a different flame brightness

Why the emissive is a knob at all: the sheet's core is already near-white, and stacked additively
across three cards it clips the moment the multiplier goes above ~2, which is how the brazier ended
up as a white blob with no flame shape (the old hand-edited material had 14). One scalar, read from
this file, decides that.

Lantern flames (the eleven small cards on the `fire_lamp_01` architecture pieces) are NOT rebuilt
here: their positions are the per-piece top centres, and re-deriving those from the merged buckets
is a separate job. They are left exactly as they are.
"""

import csv
import os

import unreal

STUDY = "C:/Users/tk/Desktop/moxiang-study"
PROJECT = "C:/Users/tk/Desktop/lingxujie"
FX_DIR = "/Game/Moxiang/FX"

# --- flame -------------------------------------------------------------------------------------
# The sheet is 4 columns x 2 rows of flame frames, played at 8 frames per second. Every card runs
# the whole sheet, which is what makes the fire move without a Niagara system.
#
# The texture is whatever `fire.mod` names, and that is `skull_flame01.tga` - an orange-yellow
# flame. Earlier drafts used `102_flame.dds`, a chartreuse flame that belongs to another effect;
# that is where the green fringe on the brazier fire came from (NEXT-SESSION 272).
FIRE_TEXTURE = "T_SkullFlame01"
FIRE_TEXTURE_PNG = "Assets/Moxiang/textures_png/skull_flame01.png"
FIRE_SHEET_COLS = 4
FIRE_SHEET_ROWS = 2
# 30 fps, not 8. The client plays these sheets at its own 30 fps tick, so eight frames cycle in about a
# quarter of a second; at 8 fps the same eight frames took a full second and the fire read as a slideshow
# of cards rather than a flame (owner: "worse than the 20-year-old original", 2026-11-29).
FIRE_FPS = 30.0
# Multiplier on the flame texture's colour. The sheet's core is already near-white, so anything
# above about 2 clips it and the flame reads as a solid white spot.
FIRE_EMISSIVE = 1.6
# Three cards crossed 60 degrees apart. One card reads as a sheet of paper from any angle, so the
# cluster is what makes the fire look solid.
#
# Size comes from the client's own quad, not from taste: fire.mod is four vertices and two triangles,
# and its OBJ (models_all_obj/fire.obj) spans x -39.63..40.06 (79.7 cm wide) and y -17.73..209.45
# (227.2 cm tall, y up). Our cards were 60 x 120 cm - half the width and barely half the height - which
# is most of why the fire looked like a lighter flame instead of a brazier fire (owner's comparison with
# the original, 2026-11-29). SM_FireQuad is a 60 cm square, so the multipliers are the .mod's size
# divided by 60: 80/60 = 1.333 wide, 227/60 = 3.787 tall.
FIRE_CARD_SIZES = ((1.333, 3.787), (1.413, 4.014), (1.493, 4.241))
FIRE_CARD_YAW_STEP = 60.0
# Share of the card's height over which the emissive ramps from zero at the bottom edge to full strength.
# It is a FRACTION OF HEIGHT, so the number has to move when the card does: 0.22 of a 120 cm card was 26 cm,
# but 0.22 of the 227 cm card was a 50 cm hole under the flame - which is exactly the gap the owner kept
# seeing after the size fix (2026-11-29). 0.06 of 227 cm is 13.6 cm, just enough to hide the texture tail.
FIRE_BOTTOM_FADE = 0.06
# The quad's pivot is its bottom edge. At 0 cm the card's bottom edge sat exactly at the bowl rim, and
# the sheet's smoky tail plus that hard edge read as a flame pasted on top of the bowl - the "fake
# junction" the owner called out (2026-11-29). The card now sinks 18 cm, so the bottom edge is hidden
# inside the bowl and the visible flame starts where the bowl's mouth is. Paired with the bottom fade in
# build_fire_material, which removes the texture's own dark tail.
FIRE_CARD_LIFT_CM = -18.0
# --- lanterns ----------------------------------------------------------------------------------
# Eleven `MX_LAMPFLAME_*` cards sit on the architecture pieces that use the `fire_lamp_01`
# texture. Ten of them are within 10 cm of a brazier - the same pot that already carries the
# `fire.chr` cluster - so they are a second flame in the same place. Hiding all eleven changed the
# brazier by nothing measurable, which is how the duplication was confirmed; the owner asked for
# them to go. The one card that is not near any brazier is a lamp of its own and stays.
LANTERN_DUPLICATE_RADIUS_CM = 100.0

# The one lantern that is a lamp of its own. Recorded here because it used to exist only inside the
# .umap: `build_level` wipes every actor before rebuilding, so the first rebuild after this script
# was written dropped it and nothing could put it back (NEXT-SESSION 283). Values read out of the
# pre-rebuild level copy saved at 2026-11-29 15:45 (Saved/level_manifest_p1.json).
LANTERN_SURVIVOR = {
    "label": "MX_LAMPFLAME_08",
    "location": (4108.30, -7655.07, 3743.18),
    "scale": (1.10, 1.10, 1.20),
}

# --- Niagara fires -----------------------------------------------------------------------------
# Ten NiagaraActors running NS_Fire on the same ten points as the brazier cards. They are invisible
# in the editor viewport (the viewport does not render Niagara, NEXT-SESSION 243), which is why their
# loss went unnoticed until a manifest diff: in PIE they are the animated flame on top of the cards.
# Positions are the ones the P1 scene held, read from the same pre-rebuild copy.
NIAGARA_SYSTEM = "/Game/Moxiang/FX/NS_Fire"
NIAGARA_FIRE_POINTS = (
    (10515.0, -9363.0, 3566.0),
    (10520.0, -8892.0, 3576.0),
    (11826.55, -9052.65, 3700.82),
    (11828.51, -8682.87, 3700.58),
    (11892.58, -10437.38, 3702.77),
    (11632.98, -10434.03, 3700.29),
    (8210.32, -4698.47, 3828.91),
    (7783.22, -4695.01, 3828.90),
    (4875.48, -13637.60, 3913.82),
    (5277.13, -13635.90, 3914.44),
)

# --- smoke -------------------------------------------------------------------------------------
# `titan_smoke.mod` names `smoke.tga`; the sheet is 512x512, 8 columns x 4 rows of wispy grey puffs
# on black. 198_smoke.dds (the draft's choice) is a different, darker puff sheet.
SMOKE_TEXTURE = "T_Smoke"
SMOKE_TEXTURE_PNG = "Assets/Moxiang/textures_png/smoke.png"
SMOKE_SHEET_COLS = 8
SMOKE_SHEET_ROWS = 4
SMOKE_FPS = 6.0
# The card's real size, from titan_smoke.mod's own bounds: min (-1.048, 0, -1.048),
# max (1.048, 5.928, 1.048) metres - a 210 x 593 cm column standing on its base. The draft used a
# 300 x 300 square, which squashed the plume.
#
# The plume is drawn 1.3x that (273 x 771) because the sheet's wisp is a thin thread: at the .mod's
# own size it disappears once the camera is more than ~6 m away, and the acceptance camera at that
# distance showed almost nothing. The proportions are the .mod's (2.82 : 1) - only the scale moved.
# That is an appearance decision, not a data one; set SMOKE_CARD_SCALE to 1.0 for the raw size.
SMOKE_CARD_SCALE = 1.3
SMOKE_CARD_CM = (210.0 * SMOKE_CARD_SCALE, 593.0 * SMOKE_CARD_SCALE)
# Where the smoke starts. Two corrections on top of the data row (NEXT-SESSION 274):
#
# 1. The `.chr` rows carry y about 170 cm above the height field - for a brazier that lands the
#    flame in the bowl, but for the smoke it left the whole card hanging a storey up, and the plume
#    read as if it came out of the roof. The card is anchored on the ground instead, plus the
#    height of the vessel the smoke leaves (a censer / furnace in the courtyard).
# 2. The sheet's frame has its lower ~26% empty (measured: the wisp occupies rows 13..95 of 128),
#    so a card whose base sits on the source shows its smoke starting a metre and a half later
#    again. The base is pushed down by that empty band.
SMOKE_SOURCE_CM = 100.0
SMOKE_SHEET_EMPTY_BOTTOM = 0.26
SMOKE_LIFT_CM = 0.0
# Explicit overrides, keyed by the row's position in the smoke list. The owner's rule
# (2026-11-29): the smoke stays at the point the data gives it. It may be lifted or lowered so it
# sits on the fire vessel that is actually there, but it must NOT be moved onto some other object
# in the city - a pagoda spire and a brazier elsewhere were both tried and both rejected. A moved
# point therefore needs a written entry here, and there is none.
SMOKE_OVERRIDES = {}
# Opacity is the puff's own brightness (a grey puff on black), scaled so the card reads as smoke.
# The sheet's brightest pixel is 133/255, so the mask alone never reaches full opacity.
SMOKE_OPACITY = 6.0
SMOKE_EMISSIVE = 0.50
# A beacon on the wall has to read from across the city against a bright sky, so it uses a second
# material built from the same sheet with more density and a darker grey.
BEACON_MATERIAL = "M_SmokeBeacon"
BEACON_OPACITY = 18.0
BEACON_EMISSIVE = 0.30

TEXTURE_SOURCES = {
    FIRE_TEXTURE: os.path.join(PROJECT, FIRE_TEXTURE_PNG),
    SMOKE_TEXTURE: os.path.join(PROJECT, SMOKE_TEXTURE_PNG),
}
QUAD_OBJ = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "fire_quad.obj")


def log(text):
    unreal.log("[LingXuJie] FX: %s" % text)


def asset_tools():
    return unreal.AssetToolsHelpers.get_asset_tools()


def connect(mel, source, source_out, target, target_in, note=""):
    """Connect two nodes and complain instead of failing silently."""
    if not mel.connect_material_expressions(source, source_out, target, target_in):
        log("connect failed: %s.%s -> %s.%s %s"
            % (source.get_name(), source_out or "(default)", target.get_name(),
               target_in or "(default)", note))
        return False
    return True


def connect_property(mel, source, source_out, property_name):
    """Feed a material output (emissive, opacity) from an expression.

    connect_material_expressions only joins two expressions - passing the material itself raises
    "Cannot nativize 'Material' as 'ToExpression'" and leaves the graph half-built.
    """
    if not mel.connect_material_property(source, source_out,
                                         getattr(unreal.MaterialProperty, property_name)):
        log("connect failed: %s.%s -> %s" % (source.get_name(), source_out or "(default)",
                                             property_name))
        return False
    return True


# ------------------------------------------------------------------------------------------------
# assets
# ------------------------------------------------------------------------------------------------

def ensure_texture(name, source_png):
    path = "%s/%s" % (FX_DIR, name)
    texture = unreal.load_asset(path)
    if texture is not None:
        return texture
    if not os.path.exists(source_png):
        log("missing texture source %s" % source_png)
        return None
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", source_png)
    task.set_editor_property("destination_path", FX_DIR)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    asset_tools().import_asset_tasks([task])
    texture = unreal.load_asset(path)
    if texture is None:
        log("import failed for %s" % name)
        return None
    # Sprite sheets are sampled through UV arithmetic, so mip filtering would bleed the next frame
    # in along the seams.
    texture.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    unreal.EditorAssetLibrary.save_loaded_asset(texture)
    log("imported %s" % name)
    return texture


def disable_nanite(mesh, name):
    """A card with an additive material cannot be Nanite; Nanite refuses anything but opaque/masked."""
    if mesh is None:
        return
    try:
        settings = mesh.get_editor_property("nanite_settings")
        if not settings.get_editor_property("enabled"):
            return
        settings.set_editor_property("enabled", False)
        mesh.set_editor_property("nanite_settings", settings)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
        log("FX: %s: Nanite disabled (additive material)" % name)
    except Exception as error:  # noqa: BLE001 - a warning here must not stop the build
        log("FX: could not disable Nanite on %s: %s" % (name, error))


def ensure_quad():
    """The 60 cm card the fire and smoke are drawn on."""
    path = "%s/SM_FireQuad" % FX_DIR
    mesh = unreal.load_asset(path)
    if mesh is not None:
        disable_nanite(mesh, "SM_FireQuad")
        return mesh
    if not os.path.exists(QUAD_OBJ):
        log("missing %s" % QUAD_OBJ)
        return None
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", QUAD_OBJ)
    task.set_editor_property("destination_path", FX_DIR)
    task.set_editor_property("destination_name", "SM_FireQuad")
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    asset_tools().import_asset_tasks([task])
    quad = unreal.load_asset(path)
    disable_nanite(quad, "SM_FireQuad")
    return quad


WAVE_OBJ = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "fire_quad_wave.obj")
WAVE_COLUMNS = 8
WAVE_ROWS = 16


def write_wave_quad_obj():
    """Write a subdivided version of fire_quad.obj: 60 cm square, pivot at the bottom edge.

    Same axes and UV convention as the flat quad (x -30..30, z 0..60, v = 1 at the bottom), only with
    enough vertices for a vertex-shader wave to have something to bend.
    """
    lines = ["# fire card quad, subdivided for a vertex wave", "mtllib none"]
    for row in range(WAVE_ROWS + 1):
        z = 60.0 * row / WAVE_ROWS
        for column in range(WAVE_COLUMNS + 1):
            x = -30.0 + 60.0 * column / WAVE_COLUMNS
            lines.append("v %.4f 1.0000 %.4f" % (x, z))
    for row in range(WAVE_ROWS + 1):
        v = 1.0 - row / float(WAVE_ROWS)
        for column in range(WAVE_COLUMNS + 1):
            u = column / float(WAVE_COLUMNS)
            lines.append("vt %.4f %.4f" % (u, v))
    stride = WAVE_COLUMNS + 1
    for row in range(WAVE_ROWS):
        for column in range(WAVE_COLUMNS):
            a = row * stride + column + 1
            b = a + 1
            c = a + stride
            d = c + 1
            lines.append("f %d/%d %d/%d %d/%d" % (a, a, b, b, d, d))
            lines.append("f %d/%d %d/%d %d/%d" % (a, a, d, d, c, c))
    os.makedirs(os.path.dirname(WAVE_OBJ), exist_ok=True)
    with open(WAVE_OBJ, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    return WAVE_OBJ


def ensure_wave_quad():
    """The subdivided card the fire is drawn on, imported once."""
    path = "%s/SM_FireQuadWave" % FX_DIR
    mesh = unreal.load_asset(path)
    if mesh is not None:
        disable_nanite(mesh, "SM_FireQuadWave")
        return mesh
    obj = write_wave_quad_obj()
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", obj)
    task.set_editor_property("destination_path", FX_DIR)
    task.set_editor_property("destination_name", "SM_FireQuadWave")
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    asset_tools().import_asset_tasks([task])
    mesh = unreal.load_asset(path)
    if mesh is None:
        log("wave quad import produced nothing")
        return None
    log("FX: SM_FireQuadWave imported (%d x %d segments)" % (WAVE_COLUMNS, WAVE_ROWS))
    disable_nanite(mesh, "SM_FireQuadWave")
    return mesh


def prepare(material, blend, two_sided=True):
    """Clear a material down to an empty unlit graph and return the expressions library.

    delete_all_material_expressions alone leaves the old nodes behind (flagged for deletion, still
    listed), so every rebuild used to pile another graph on top: M_FireSubUV reached 38 expressions
    over four runs. Deleting them one by one afterwards is what actually empties it.
    """
    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(material)
    for expression in mel.get_material_expressions(material):
        mel.delete_material_expression(material, expression)
    left = len(mel.get_material_expressions(material))
    if left:
        log("graph not empty after clear: %d expressions left on %s"
            % (left, material.get_name()))
    material.set_editor_property("blend_mode", blend)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", two_sided)
    return mel


def sheet_uv(mel, material, cols, rows, fps, top, phase=None):
    """frame = floor((Time + Phase) * fps); uv = uv * (1/cols, 1/rows) + (col, row) fractional cell.

    Constants are separate nodes rather than the Multiply node's own const inputs, which are not
    reachable as editor properties from Python. `phase` (a scalar parameter node, seconds) shifts the
    counter so several cards can run the same sheet out of step.
    """
    time = mel.create_material_expression(material, unreal.MaterialExpressionTime, -1600, top)
    clock = time
    if phase is not None:
        shifted = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -1450, top)
        connect(mel, time, "", shifted, "A")
        connect(mel, phase, "", shifted, "B")
        clock = shifted
    rate = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1600, top + 120)
    rate.set_editor_property("r", float(fps))
    ticks = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -1400, top)
    counter = mel.create_material_expression(material, unreal.MaterialExpressionFloor, -1250, top)
    frames = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1250, top + 120)
    frames.set_editor_property("r", float(cols))
    col_fmod = mel.create_material_expression(material, unreal.MaterialExpressionFmod, -1050, top)
    col = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -900, top)
    row_frames = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1050, top + 220)
    row_floor = mel.create_material_expression(material, unreal.MaterialExpressionFloor, -900, top + 220)
    rows_rule = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1050, top + 340)
    rows_rule.set_editor_property("r", float(rows))
    row_fmod = mel.create_material_expression(material, unreal.MaterialExpressionFmod, -750, top + 220)
    row = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -600, top + 220)

    connect(mel, clock, "", ticks, "A")
    connect(mel, rate, "", ticks, "B")
    connect(mel, ticks, "", counter, "")
    connect(mel, counter, "", col_fmod, "A")
    connect(mel, frames, "", col_fmod, "B")
    connect(mel, col_fmod, "", col, "A")
    connect(mel, frames, "", col, "B")
    connect(mel, counter, "", row_frames, "A")
    connect(mel, frames, "", row_frames, "B")
    connect(mel, row_frames, "", row_floor, "")
    connect(mel, row_floor, "", row_fmod, "A")
    connect(mel, rows_rule, "", row_fmod, "B")
    connect(mel, row_fmod, "", row, "A")
    connect(mel, rows_rule, "", row, "B")

    uv = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate,
                                        -1400, top + 500)
    uv_scale = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector,
                                              -1400, top + 640)
    uv_scale.set_editor_property("r", 1.0 / cols)
    uv_scale.set_editor_property("g", 1.0 / rows)
    uv_mul = mel.create_material_expression(material, unreal.MaterialExpressionMultiply,
                                            -1000, top + 520)
    cell = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector,
                                          -450, top + 120)
    offset = mel.create_material_expression(material, unreal.MaterialExpressionAdd,
                                            -750, top + 520)
    connect(mel, uv, "", uv_mul, "A")
    connect(mel, uv_scale, "", uv_mul, "B")
    connect(mel, col, "", cell, "A")
    connect(mel, row, "", cell, "B")
    connect(mel, uv_mul, "", offset, "A")
    connect(mel, cell, "", offset, "B")

    sample = mel.create_material_expression(material, unreal.MaterialExpressionTextureSample,
                                            -300, top + 400)
    connect(mel, offset, "", sample, "UVs")
    return sample


def add_fire_wobble(mel, material, mask_v, uv_node):
    """Bend the card sideways with a travelling sine, anchored at the bottom edge.

    mask_v carries V (1 at the bottom, 0 at the top, matching the OBJ's UVs). height = 1 - V, so the
    displacement is zero at the bottom (the edge stays inside the brazier) and largest at the tip. The
    phase includes V so the wave travels up the card instead of the whole quad sliding sideways.
    """
    one = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -700, 1100)
    one.set_editor_property("r", 1.0)
    height = mel.create_material_expression(material, unreal.MaterialExpressionSubtract, -560, 1080)
    connect(mel, one, "", height, "A")
    connect(mel, mask_v, "", height, "B")

    squared = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -420, 1100)
    cubed = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -280, 1140)
    connect(mel, height, "", squared, "A")
    connect(mel, height, "", squared, "B")
    connect(mel, squared, "", cubed, "A")
    connect(mel, height, "", cubed, "B")

    speed = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -700, 1240)
    speed.set_editor_property("r", 2.2)
    time = mel.create_material_expression(material, unreal.MaterialExpressionTime, -860, 1240)
    travel = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -700, 1360)
    travel.set_editor_property("r", 6.0)
    phase_time = mel.create_material_expression(material, unreal.MaterialExpressionMultiply,
                                                -560, 1240)
    phase_uv = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -560, 1360)
    phase = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -420, 1300)
    connect(mel, time, "", phase_time, "A")
    connect(mel, speed, "", phase_time, "B")
    connect(mel, mask_v, "", phase_uv, "A")
    connect(mel, travel, "", phase_uv, "B")
    connect(mel, phase_time, "", phase, "A")
    connect(mel, phase_uv, "", phase, "B")

    wave = mel.create_material_expression(material, unreal.MaterialExpressionSine, -280, 1300)
    connect(mel, phase, "", wave, "")
    amplitude = mel.create_material_expression(material, unreal.MaterialExpressionConstant,
                                               -280, 1420)
    amplitude.set_editor_property("r", 16.0)
    scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -120, 1300)
    connect(mel, wave, "", scaled, "A")
    connect(mel, amplitude, "", scaled, "B")
    sway = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 20, 1240)
    connect(mel, scaled, "", sway, "A")
    connect(mel, cubed, "", sway, "B")

    zero = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 20, 1380)
    zero.set_editor_property("r", 0.0)
    pair = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector, 160, 1300)
    connect(mel, sway, "", pair, "A")
    connect(mel, zero, "", pair, "B")
    offset = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector, 300, 1300)
    connect(mel, pair, "", offset, "A")
    connect(mel, zero, "", offset, "B")
    connect_property(mel, offset, "", "MP_WORLD_POSITION_OFFSET")


def build_fire_material(emissive=FIRE_EMISSIVE):
    """Additive, unlit, two-sided; the sheet runs on Time and the colour is tex(uv) * emissive.

    A Phase scalar parameter offsets the frame counter, so the three cross cards can play the same sheet
    out of step. All three in lockstep is what made the fire read as one card flipping rather than a
    volume (2026-11-29).
    """
    path = "%s/M_FireSubUV" % FX_DIR
    material = unreal.load_asset(path)
    if material is None:
        log("M_FireSubUV is missing; run() should have created it")
        return None
    mel = prepare(material, unreal.BlendMode.BLEND_ADDITIVE)
    phase = mel.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -1800, 0)
    phase.set_editor_property("parameter_name", "Phase")
    phase.set_editor_property("default_value", 0.0)
    sample = sheet_uv(mel, material, FIRE_SHEET_COLS, FIRE_SHEET_ROWS, FIRE_FPS, 0, phase)
    texture = ensure_texture(FIRE_TEXTURE, TEXTURE_SOURCES[FIRE_TEXTURE])
    if texture is None:
        return None
    sample.set_editor_property("texture", texture)
    gain = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 0, 500)
    level = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 0, 640)
    level.set_editor_property("r", float(emissive))
    connect(mel, sample, "RGB", gain, "A")
    connect(mel, level, "", gain, "B")

    # Bottom fade: uv.y = 0 at the card's bottom edge. ramp = saturate(uv.y / FADE_END), so the emissive
    # reaches full strength at FADE_END of the card's height and is zero at the very edge. This is what
    # hides the texture's smoky tail and the quad's hard edge inside the brazier bowl.
    tex_coord = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate,
                                               -760, 700)
    # Mask V out of the float2 first: multiplying a 2-channel value into the 3-channel colour left the blue
    # channel unmapped and the graph failed to compile, which renders as the grey default material.
    mask_v = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask, -600, 700)
    mask_v.set_editor_property("r", False)
    mask_v.set_editor_property("g", True)
    mask_v.set_editor_property("b", False)
    mask_v.set_editor_property("a", False)
    fade_inv = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -600, 840)
    fade_inv.set_editor_property("r", 1.0 / FIRE_BOTTOM_FADE)
    fade_scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply,
                                                 -420, 740)
    fade_ramp = mel.create_material_expression(material, unreal.MaterialExpressionSaturate, -260, 740)
    faded = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -90, 620)
    connect(mel, tex_coord, "", mask_v, "")
    connect(mel, mask_v, "", fade_scaled, "A")
    connect(mel, fade_inv, "", fade_scaled, "B")
    connect(mel, fade_scaled, "", fade_ramp, "")
    # Horizontal edge fade: min(u, 1-u) is 0 at either vertical edge and 0.5 down the middle, so the card
    # has no visible left/right boundary. Combined with the bottom fade this removes the rectangle.
    mask_u = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask, -600, 900)
    mask_u.set_editor_property("r", True)
    mask_u.set_editor_property("g", False)
    mask_u.set_editor_property("b", False)
    mask_u.set_editor_property("a", False)
    one_again = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -760, 1020)
    one_again.set_editor_property("r", 1.0)
    flipped = mel.create_material_expression(material, unreal.MaterialExpressionSubtract, -600, 1020)
    edge_min = mel.create_material_expression(material, unreal.MaterialExpressionMin, -450, 940)
    edge_gain = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -450, 1060)
    edge_gain.set_editor_property("r", 4.0)
    edge_scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply,
                                                 -300, 960)
    edge_fade = mel.create_material_expression(material, unreal.MaterialExpressionSaturate, -160, 960)
    connect(mel, tex_coord, "", mask_u, "")
    connect(mel, one_again, "", flipped, "A")
    connect(mel, mask_u, "", flipped, "B")
    connect(mel, mask_u, "", edge_min, "A")
    connect(mel, flipped, "", edge_min, "B")
    connect(mel, edge_min, "", edge_scaled, "A")
    connect(mel, edge_gain, "", edge_scaled, "B")
    connect(mel, edge_scaled, "", edge_fade, "")

    connect(mel, gain, "", faded, "A")
    connect(mel, fade_ramp, "", faded, "B")
    combined = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 40, 760)
    connect(mel, faded, "", combined, "A")
    connect(mel, edge_fade, "", combined, "B")
    connect_property(mel, combined, "", "MP_EMISSIVE_COLOR")

    add_fire_wobble(mel, material, mask_v, combined)

    # Nothing may cut the card: where a card sank into the bowl, the depth test drew a hard line across
    # the flame, which read as a seam (2026-11-29).
    material.set_editor_property("disable_depth_test", True)

    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("M_FireSubUV rebuilt: additive unlit, %dx%d sheet at %.0f fps, emissive x%.2f, bottom fade "
        "%.0f%% of the card, Phase parameter"
        % (FIRE_SHEET_COLS, FIRE_SHEET_ROWS, FIRE_FPS, emissive, FIRE_BOTTOM_FADE * 100.0))
    rebuild_fire_instances(material)
    return material


FIRE_CARD_PHASES = (0.0, 0.37, 0.71)


def rebuild_fire_instances(material):
    """One material instance per card phase, so the three cards are never on the same frame."""
    for index, phase in enumerate(FIRE_CARD_PHASES):
        name = "M_FireSubUV_Card%d" % index
        path = "%s/%s" % (FX_DIR, name)
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            instance = unreal.EditorAssetLibrary.load_asset(path)
        else:
            tools = unreal.AssetToolsHelpers.get_asset_tools()
            instance = tools.create_asset(name, FX_DIR, unreal.MaterialInstanceConstant,
                                          unreal.MaterialInstanceConstantFactoryNew())
        unreal.MaterialEditingLibrary.set_material_instance_parent(instance, material)
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
            instance, "Phase", phase)
        unreal.EditorAssetLibrary.save_loaded_asset(instance)
    log("FX: fire card instances rebuilt with phases %s" % (FIRE_CARD_PHASES,))


def build_smoke_material(name="M_SmokeCard", opacity=None, emissive=None):
    """Translucent grey smoke playing the 8x4 sheet; opacity is the puff's own brightness.

    The sheet has no alpha - a grey puff on black - so a weighted dot product of the RGB doubles
    as the density mask. A plain luminance would do as well; the weights keep the slightly warm
    grey from clipping.

    The same sheet is used twice: a censer in a courtyard wants it thin, a beacon on the wall wants
    it to read from across the city, so this builder is called twice with different gains rather
    than adding a second sprite sheet.
    """
    path = "%s/%s" % (FX_DIR, name)
    opacity = SMOKE_OPACITY if opacity is None else opacity
    emissive = SMOKE_EMISSIVE if emissive is None else emissive
    material = unreal.load_asset(path)
    if material is None:
        material = asset_tools().create_asset(name, FX_DIR, unreal.Material,
                                              unreal.MaterialFactoryNew())
        if material is None:
            log("could not create %s" % name)
            return None
        log("created %s" % name)
    mel = prepare(material, unreal.BlendMode.BLEND_TRANSLUCENT)
    sample = sheet_uv(mel, material, SMOKE_SHEET_COLS, SMOKE_SHEET_ROWS, SMOKE_FPS, 0)
    texture = ensure_texture(SMOKE_TEXTURE, TEXTURE_SOURCES[SMOKE_TEXTURE])
    if texture is None:
        return None
    sample.set_editor_property("texture", texture)
    weights = mel.create_material_expression(material, unreal.MaterialExpressionConstant3Vector,
                                             0, 200)
    weights.set_editor_property("constant", unreal.LinearColor(0.30, 0.60, 0.10, 1.0))
    density = mel.create_material_expression(material, unreal.MaterialExpressionDotProduct, 200, 200)
    opacity_node = mel.create_material_expression(material, unreal.MaterialExpressionMultiply,
                                                 400, 200)
    strength = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 200, 340)
    strength.set_editor_property("r", float(opacity))
    emissive_node = mel.create_material_expression(material, unreal.MaterialExpressionConstant,
                                                  200, 520)
    emissive_node.set_editor_property("r", float(emissive))
    connect(mel, sample, "RGB", density, "A")
    connect(mel, weights, "", density, "B")
    connect(mel, density, "", opacity_node, "A")
    connect(mel, strength, "", opacity_node, "B")
    connect_property(mel, opacity_node, "", "MP_OPACITY")
    connect_property(mel, emissive_node, "", "MP_EMISSIVE_COLOR")
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("%s rebuilt: translucent, %dx%d sheet at %.0f fps, opacity x%.2f, emissive %.2f"
        % (name, SMOKE_SHEET_COLS, SMOKE_SHEET_ROWS, SMOKE_FPS, opacity, emissive))
    return material


# ------------------------------------------------------------------------------------------------
# placement
# ------------------------------------------------------------------------------------------------

def table_rows():
    path = os.path.join(STUDY, "tables", "map_objects.csv")
    with open(path, encoding="utf-8-sig") as handle:
        rows = [r for r in csv.DictReader(handle) if r.get("map_id") == "17"]
    return ([r for r in rows if r["model"].lower() == "fire.chr"],
            [r for r in rows if r["model"].lower() == "titan_smoke.chr"])


def to_ue(row):
    """Table (x, y, z) in the client basis -> Unreal (x, -z, y)."""
    return unreal.Vector(float(row["x"]), -float(row["z"]), float(row["y"]))


def spawn_or_fit(sub, label, location, rotation, scale, mesh, material):
    actor = None
    for candidate in sub.get_all_level_actors():
        if candidate.get_actor_label() == label:
            actor = candidate
            break
    if actor is None:
        actor = sub.spawn_actor_from_class(unreal.StaticMeshActor, location, rotation)
        if actor is None:
            log("could not spawn %s" % label)
            return None
        actor.set_actor_label(label)
    else:
        actor.set_actor_location(location, False, False)
        actor.set_actor_rotation(rotation, False)
    actor.set_actor_scale3d(scale)
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is not None:
        component.set_static_mesh(mesh)
        component.set_material(0, material)
    return actor


GLOW_SIZE_CM = 86.0
GLOW_LIFT_CM = 4.0


def build_glow_material():
    """Additive radial glow, no texture: a soft orange disc for the bowl mouth.

    The bowl's interior is its own emissive surface, so without something bridging them the eye reads
    "glowing bowl" and "flame" as two separate objects meeting at a line. A wide, soft, additive disc in
    the mouth makes the transition light instead of an edge (2026-11-29).
    """
    path = "%s/M_FireGlow" % FX_DIR
    material = unreal.load_asset(path)
    if material is None:
        material = asset_tools().create_asset("M_FireGlow", FX_DIR, unreal.Material,
                                              unreal.MaterialFactoryNew())
    if material is None:
        return None
    mel = prepare(material, unreal.BlendMode.BLEND_ADDITIVE)
    uv = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate,
                                        -900, 0)
    half = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector,
                                          -900, 140)
    half.set_editor_property("r", 0.5)
    half.set_editor_property("g", 0.5)
    offset = mel.create_material_expression(material, unreal.MaterialExpressionSubtract, -740, 60)
    length = mel.create_material_expression(material, unreal.MaterialExpressionLength, -580, 60)
    scale = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -580, 180)
    scale.set_editor_property("r", 1.6)
    scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -420, 120)
    one = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -420, 240)
    one.set_editor_property("r", 1.0)
    inverted = mel.create_material_expression(material, unreal.MaterialExpressionSubtract,
                                              -260, 120)
    radial = mel.create_material_expression(material, unreal.MaterialExpressionSaturate, -110, 120)
    squared = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 30, 120)
    colour = mel.create_material_expression(material, unreal.MaterialExpressionConstant3Vector,
                                            190, 120)
    colour.set_editor_property("constant", unreal.LinearColor(1.0, 0.55, 0.18, 1.0))
    tinted = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 330, 120)
    connect(mel, uv, "", offset, "A")
    connect(mel, half, "", offset, "B")
    connect(mel, offset, "", length, "")
    connect(mel, length, "", scaled, "A")
    connect(mel, scale, "", scaled, "B")
    connect(mel, one, "", inverted, "A")
    connect(mel, scaled, "", inverted, "B")
    connect(mel, inverted, "", radial, "")
    connect(mel, radial, "", squared, "A")
    connect(mel, radial, "", squared, "B")
    connect(mel, colour, "", tinted, "A")
    connect(mel, squared, "", tinted, "B")
    connect_property(mel, tinted, "", "MP_EMISSIVE_COLOR")
    material.set_editor_property("disable_depth_test", True)
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("M_FireGlow rebuilt: additive radial disc, depth test off")
    return material


EMBER_SCALE = 0.55
EMBER_SIZES = ((1.0, 1.0), (1.15, 0.95), (0.9, 1.1))
EMBER_YAWS = (0.0, 55.0, 115.0)
EMBER_SINK_CM = 8.0


def place_embers(mesh, material):
    """Short wide cards inside the bowl, so the pot is full of fire instead of showing its dark liner.

    Without this the flame's lower body ends and the brazier's dark inner wall shows through, which is the
    seam the owner keeps seeing (2026-11-29). The embers reuse the same sheet and the same phase instances,
    so they cost nothing but three actors per fire.
    """
    fire_rows, _ = table_rows()
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    placed = 0
    for index, row in enumerate(fire_rows):
        point = to_ue(row)
        for card, ((width, height), yaw) in enumerate(zip(EMBER_SIZES, EMBER_YAWS)):
            location = unreal.Vector(point.x, point.y, point.z - EMBER_SINK_CM)
            rotation = unreal.Rotator(pitch=0.0, yaw=yaw, roll=0.0)
            scale = unreal.Vector(FIRE_CARD_SIZES[0][0] * width * EMBER_SCALE,
                                  1.0,
                                  FIRE_CARD_SIZES[0][1] * height * EMBER_SCALE)
            card_material = unreal.load_asset("%s/M_FireSubUV_Card%d" % (FX_DIR, card)) or material
            if spawn_or_fit(sub, "MX_EMBER_%02d_%d" % (index, card), location, rotation, scale,
                            mesh, card_material):
                placed += 1
    log("bowl embers: %d" % placed)
    return placed


def place_glow(mesh, material):
    """One flat disc per fire point, lying in the bowl mouth."""
    fire_rows, _ = table_rows()
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    placed = 0
    for index, row in enumerate(fire_rows):
        point = to_ue(row)
        location = unreal.Vector(point.x, point.y, point.z + GLOW_LIFT_CM)
        rotation = unreal.Rotator(pitch=90.0, yaw=0.0, roll=0.0)
        scale = unreal.Vector(GLOW_SIZE_CM / 60.0, GLOW_SIZE_CM / 60.0, 1.0)
        if spawn_or_fit(sub, "MX_FIREGLOW_%02d" % index, location, rotation, scale, mesh, material):
            placed += 1
    log("bowl glows: %d" % placed)
    return placed


def place_fire(mesh, material, lift=None):
    fire_rows, _ = table_rows()
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    lift = FIRE_CARD_LIFT_CM if lift is None else lift
    placed = 0
    for index, row in enumerate(fire_rows):
        point = to_ue(row)
        for card, (width, height) in enumerate(FIRE_CARD_SIZES):
            location = unreal.Vector(point.x, point.y, point.z + lift)
            rotation = unreal.Rotator(pitch=0.0, yaw=card * FIRE_CARD_YAW_STEP, roll=0.0)
            scale = unreal.Vector(width, 1.0, height)
            # Each card gets its own phase instance, so the cross never flips in lockstep.
            card_material = unreal.load_asset("%s/M_FireSubUV_Card%d" % (FX_DIR, card)) or material
            if spawn_or_fit(sub, "MX_FLAME_%02d_%d" % (index, card), location, rotation, scale,
                            mesh, card_material):
                placed += 1
    log("brazier fires: %d cards on %d points" % (placed, len(fire_rows)))
    return placed


def ground_height(x, depth):
    """Height-field surface at a client (x, depth) point, or None when it cannot be sampled.

    The field is the surface the client stands on and the terrain renders it at full resolution
    (NEXT-SESSION 270), so it is the right reference for "where the courtyard floor is".
    """
    try:
        import place_objects
    except Exception as exc:  # noqa: BLE001 - the fire still works without the ground sample
        log("could not import place_objects for the ground sample: %r" % exc)
        return None
    return place_objects.surface_height(x, depth)


def place_smoke(mesh, material, source_cm=None, beacon_material=None):
    _, smoke_rows = table_rows()
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    placed = 0
    source = SMOKE_SOURCE_CM if source_cm is None else source_cm
    for index, row in enumerate(smoke_rows):
        point = to_ue(row)
        width, height = SMOKE_CARD_CM
        override = SMOKE_OVERRIDES.get(index)
        use = material
        if override:
            point = unreal.Vector(override["x"], override["y"], override["anchor_z"])
            scale_up = float(override.get("scale", 1.0))
            width, height = width * scale_up, height * scale_up
            if override.get("material") == "beacon" and beacon_material is not None:
                use = beacon_material
            # anchor_z is where the smoke should first be seen, so only the empty band is removed.
            base = point.z - height * SMOKE_SHEET_EMPTY_BOTTOM
            ground = point.z
        else:
            ground = ground_height(float(row["x"]), float(row["z"]))
            if ground is None:
                log("smoke %d: no height-field sample, keeping the table height" % index)
                ground = point.z
            # Stand the sprite's first visible smoke on top of the vessel, not the card's empty
            # bottom.
            base = ground + source + SMOKE_LIFT_CM - height * SMOKE_SHEET_EMPTY_BOTTOM
        location = unreal.Vector(point.x, point.y, base)
        scale = unreal.Vector(width / 60.0, 1.0, height / 60.0)
        if spawn_or_fit(sub, "MX_SMOKE_%02d" % index, location,
                        unreal.Rotator(0.0, 0.0, 0.0), scale, mesh, use):
            placed += 1
        print("smoke %d: %s -> card base %.0f (top %.0f)%s"
              % (index, "override" if override else "ground %.0f" % ground,
                 base, base + height, (" [" + override["note"] + "]") if override else ""))
    log("smoke: %d cards" % placed)
    return placed


def hide_niagara_icons():
    """Turn off the editor's sprite + arrow icons on the NiagaraActors.

    A NiagaraActor carries a BillboardComponent ("Sprite") and an ArrowComponent purely as viewport
    affordances. They draw on top of the flame in every capture - a grey sphere with a green arrow -
    and the fire itself comes from the NiagaraComponent, so hiding them changes nothing about the
    effect. The editor viewport does not render Niagara anyway (NEXT-SESSION 243). The light actors
    have the same class of icon, so the work lives in one shared tool.
    """
    try:
        import hide_editor_icons
    except Exception as exc:  # noqa: BLE001 - a missing helper must not stop the fire rebuild
        log("could not import hide_editor_icons: %r" % exc)
        return 0
    return hide_editor_icons.hide(("MX_NFIRE",))


def prune_duplicate_lanterns(radius=LANTERN_DUPLICATE_RADIUS_CM):
    """Remove the lamp-flame cards that share a point with a brazier.

    Both are flames burning in the same bowl, so the second card only adds brightness. Measured
    before removing: every one of the ten is within 10 cm of a `fire.chr` row, while the eleventh
    (4108, -7655) is hundreds of metres from any of them.
    """
    fire_rows, _ = table_rows()
    points = [to_ue(row) for row in fire_rows]
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = []
    for actor in list(sub.get_all_level_actors()):
        label = actor.get_actor_label()
        if not label.startswith("MX_LAMPFLAME"):
            continue
        location = actor.get_actor_location()
        for point in points:
            flat = ((location.x - point.x) ** 2 + (location.y - point.y) ** 2) ** 0.5
            if flat <= radius and abs(location.z - point.z) <= radius:
                removed.append(label)
                sub.destroy_actor(actor)
                break
    log("lantern flames: removed %d duplicates, kept %d"
        % (len(removed), len([a for a in sub.get_all_level_actors()
                              if a.get_actor_label().startswith("MX_LAMPFLAME")])))
    return removed


def place_lantern_flame(mesh, material):
    """Put back the one lantern card that is not a duplicate of a brazier.

    It has to be created here rather than left in the .umap: a rebuild clears the level, and an
    actor no script creates does not come back. Runs before prune_duplicate_lanterns(), which keeps
    it because it is hundreds of metres from every fire row.
    """
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = spawn_or_fit(
        sub, LANTERN_SURVIVOR["label"], unreal.Vector(*LANTERN_SURVIVOR["location"]),
        unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0),
        unreal.Vector(*LANTERN_SURVIVOR["scale"]), mesh, material)
    log("lantern flame: %s placed=%s" % (LANTERN_SURVIVOR["label"], actor is not None))
    return 1 if actor else 0


def place_niagara_fires():
    """Re-create the ten NS_Fire NiagaraActors, reusing any that already exist by label."""
    system = unreal.EditorAssetLibrary.load_asset(NIAGARA_SYSTEM)
    if system is None:
        log("niagara fires: %s missing" % NIAGARA_SYSTEM)
        return 0
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    existing = {}
    for actor in sub.get_all_level_actors():
        label = actor.get_actor_label()
        if label.startswith("MX_NFIRE"):
            existing[label] = actor

    placed = 0
    for index, point in enumerate(NIAGARA_FIRE_POINTS):
        label = "MX_NFIRE_%02d" % index
        location = unreal.Vector(*point)
        actor = existing.get(label)
        if actor is None:
            actor = sub.spawn_actor_from_class(unreal.NiagaraActor, location,
                                               unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
            if actor is None:
                log("niagara fires: could not spawn %s" % label)
                continue
            actor.set_actor_label(label)
        else:
            actor.set_actor_location(location, False, False)
        component = actor.get_component_by_class(unreal.NiagaraComponent)
        if component is not None:
            component.set_editor_property("asset", system)
            component.set_editor_property("auto_activate", True)
        placed += 1
    log("niagara fires: %d of %d" % (placed, len(NIAGARA_FIRE_POINTS)))
    return placed


def run(fire_emissive=None, fire_lift=None, smoke=True, save=True):
    mesh = ensure_quad()
    if mesh is None:
        return 0
    fire_material = build_fire_material(FIRE_EMISSIVE if fire_emissive is None else fire_emissive)
    if fire_material is None:
        return 0
    wave_mesh = ensure_wave_quad()
    cards = place_fire(wave_mesh or mesh, fire_material, fire_lift)
    glow_material = build_glow_material()
    glow = place_glow(mesh, glow_material) if glow_material is not None else 0
    embers = place_embers(wave_mesh or mesh, fire_material)
    place_lantern_flame(mesh, fire_material)
    prune_duplicate_lanterns()
    place_niagara_fires()
    if smoke:
        smoke_material = build_smoke_material()
        beacon_material = None
        if any(o.get("material") == "beacon" for o in SMOKE_OVERRIDES.values()):
            beacon_material = build_smoke_material(BEACON_MATERIAL, BEACON_OPACITY, BEACON_EMISSIVE)
        if smoke_material is not None:
            place_smoke(mesh, smoke_material, beacon_material=beacon_material)
    hide_niagara_icons()
    if save:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
        log("level saved")
    return cards


if __name__ == "__main__":
    run()

