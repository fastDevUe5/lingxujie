"""Project data validators: the rules that were audit scripts, now enforced by the editor on save.

Epic's DataValidation plugin (enabled in LingXuJie.uproject) runs every registered validator when an
asset is saved, because UDataValidationSettings::bValidateOnSave defaults to true. Its own header says
"C++ and Blueprint validators will be gathered on editor start, while python validators need to register
themselves" - init_unreal.py does that registration at startup.

Three rules, each one a regression this project actually suffered:

1. Bucket materials must bind a texture, and the NO_V_FLIP ones must bind the asset imported from the
   research TIF. Binding the DDS-derived PNG instead flips the sprite vertically: the grass sampled bark
   (2026-11-29) while labels, positions and the masked flag all still looked right.
2. A bucket the city manifest marks masked must have a masked parent material, otherwise its cut-out
   geometry renders as a solid card.
3. Textures under /Game/Moxiang stay inside the 2K budget from AGENTS 0.6.

Findings are reported through asset_fails / asset_warning, so they appear in the Message Log and in a
commandlet run, not only in a screenshot.
"""

import json
import os

import unreal

# Keep in sync with Tools/build_map_obj.py NO_V_FLIP_REASONS; Tools/audit_data.py compares the two and
# reports drift, so this duplication cannot rot silently.
NO_V_FLIP = {"jp_light00", "n_grass_002"}
VERIFIED_TEXTURE_DIR = "/Game/Moxiang/Props/Textures"

BUCKET_PREFIX = "M_LZ_"
TEXTURE_BUDGET = 2048
MOXIANG_ROOT = "/Game/Moxiang"

_ARCH_MANIFEST = os.path.join(unreal.Paths.project_dir(), "Assets", "Moxiang", "ue_import",
                              "17_arch.json")


def _masked_materials():
    """Material name -> bool, from the city manifest the builder writes."""
    try:
        with open(_ARCH_MANIFEST, encoding="utf-8") as handle:
            manifest = json.load(handle)
    except Exception:  # noqa: BLE001 - a missing manifest must not break validation
        return {}
    flags = {}
    for group in manifest.get("groups", []):
        material = group.get("material")
        if material:
            flags[material] = bool(group.get("masked"))
    return flags


def _base_texture(material):
    """The BaseTex a material instance resolves to, following the parent chain."""
    guard = 0
    current = material
    while isinstance(current, unreal.MaterialInstance) and guard < 8:
        try:
            for value in current.get_editor_property("texture_parameter_values"):
                if str(value.parameter_info.name) == "BaseTex" and value.parameter_value:
                    return value.parameter_value
        except Exception:  # noqa: BLE001
            pass
        try:
            current = current.get_editor_property("parent")
        except Exception:  # noqa: BLE001
            return None
        guard += 1
    return None


def _blend_mode(material):
    guard = 0
    current = material
    while isinstance(current, unreal.MaterialInstance) and guard < 8:
        try:
            current = current.get_editor_property("parent")
        except Exception:  # noqa: BLE001
            return None
        guard += 1
    if current is None:
        return None
    try:
        return current.get_editor_property("blend_mode")
    except Exception:  # noqa: BLE001
        return None


@unreal.uclass()
class BucketTextureValidator(unreal.EditorValidatorBase):
    """Anything sampling a NO_V_FLIP texture must sample the verified copy; a bucket must sample something.

    The rule is keyed on the texture, not on the material's name: a scratch material that binds
    /Game/Moxiang/n_grass_002 is exactly as wrong as the bucket was, and the name-based version let that
    slip through the first time it was tested (the probe instances were called _valtest_*).
    """

    @unreal.ufunction(override=True)
    def k2_can_validate_asset(self, asset):
        """True only when validate below will answer VALID or INVALID.

        Answering True and then returning NotValidated makes the engine ensure
        (EditorValidatorBase.cpp:31), which lands in the crash reporter - it happened at 18:57 today.
        """
        if not isinstance(asset, unreal.MaterialInstanceConstant):
            return False
        if asset.get_name().startswith(BUCKET_PREFIX):
            return True
        texture = _base_texture(asset)
        return texture is not None and texture.get_name().lower() in NO_V_FLIP

    @unreal.ufunction(override=True)
    def k2_validate_loaded_asset(self, asset):
        name = asset.get_name()
        is_bucket = name.startswith(BUCKET_PREFIX)
        texture = _base_texture(asset)

        if texture is None:
            self.asset_fails(asset, unreal.Text(
                "%s binds no BaseTex; the bucket will render with the parent's default texture"
                % name))
            return unreal.DataValidationResult.INVALID

        stem = texture.get_name().lower()
        path = texture.get_path_name()
        if stem in NO_V_FLIP and VERIFIED_TEXTURE_DIR not in path:
            self.asset_fails(asset, unreal.Text(
                "%s samples %s, which is the vertically flipped copy: bind %s/%s instead. The flipped "
                "copy samples a different part of the atlas (2026-11-29: the grass bucket sampled bark)."
                % (name, path, VERIFIED_TEXTURE_DIR, stem)))
            return unreal.DataValidationResult.INVALID

        self.asset_passes(asset)
        return unreal.DataValidationResult.VALID


@unreal.uclass()
class BucketMaskedValidator(unreal.EditorValidatorBase):
    """A bucket the manifest says is masked must actually have a masked parent."""

    _flags = None

    @unreal.ufunction(override=True)
    def k2_can_validate_asset(self, asset):
        """Only materials the city manifest marks masked; anything else is not this rule's business."""
        if not isinstance(asset, unreal.MaterialInstanceConstant):
            return False
        if BucketMaskedValidator._flags is None:
            BucketMaskedValidator._flags = _masked_materials()
        return bool(BucketMaskedValidator._flags.get(asset.get_name()))

    @unreal.ufunction(override=True)
    def k2_validate_loaded_asset(self, asset):
        name = asset.get_name()
        blend = _blend_mode(asset)
        if blend != unreal.BlendMode.BLEND_MASKED:
            self.asset_fails(asset, unreal.Text(
                "%s is a masked bucket in 17_arch.json but its parent material is %s; the cut-out "
                "will render as a solid card" % (name, blend)))
            return unreal.DataValidationResult.INVALID

        self.asset_passes(asset)
        return unreal.DataValidationResult.VALID


@unreal.uclass()
class TextureBudgetValidator(unreal.EditorValidatorBase):
    """/Game/Moxiang textures stay within the 2K budget."""

    @unreal.ufunction(override=True)
    def k2_can_validate_asset(self, asset):
        return (isinstance(asset, unreal.Texture2D)
                and asset.get_path_name().startswith(MOXIANG_ROOT))

    @unreal.ufunction(override=True)
    def k2_validate_loaded_asset(self, asset):
        width = asset.blueprint_get_size_x()
        height = asset.blueprint_get_size_y()
        if max(width, height) > TEXTURE_BUDGET:
            self.asset_fails(asset, unreal.Text(
                "%s is %dx%d, over the %d budget in AGENTS 0.6"
                % (asset.get_name(), width, height, TEXTURE_BUDGET)))
            return unreal.DataValidationResult.INVALID
        self.asset_passes(asset)
        return unreal.DataValidationResult.VALID


VALIDATORS = (BucketTextureValidator, BucketMaskedValidator, TextureBudgetValidator)

# The subsystem keeps raw pointers, so the objects must outlive this call; module scope is what keeps
# the python wrappers alive.
_INSTANCES = []


def register():
    """Register every validator with the editor subsystem; returns how many were added."""
    subsystem = unreal.get_editor_subsystem(unreal.EditorValidatorSubsystem)
    if subsystem is None:
        return 0
    added = 0
    for cls in VALIDATORS:
        try:
            instance = cls()
            subsystem.add_validator(instance)
            _INSTANCES.append(instance)
            added += 1
        except Exception as error:  # noqa: BLE001 - one bad validator must not stop the rest
            unreal.log_error("[LingXuJie] VALIDATORS: %s failed to register: %s"
                             % (cls.__name__, error))
    return added
