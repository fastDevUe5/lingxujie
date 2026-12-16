"""Locate the client's source files when the research checkout is not on disk.

Until 2026-12-02 every character tool read from ``C:\\Users\\tk\\Desktop\\moxiang-study``.
That checkout is gone (NEXT-SESSION 439): the owner supplied the current CN2025 installer
(``Desktop\\mx\\MXCN_241028.exe``) and the read-only extraction from it lives under
``Saved/CharacterExtraction/<stamp>/``. The sources themselves never changed, only where they
are unpacked, so the tools ask this module for a path instead of hard-coding the old one.

Resolution order, first hit wins:

1. ``MOXIANG_STUDY`` env var, then the classic checkout, ``<root>/resources/<kind>/<name>``;
2. the newest ``Saved/CharacterExtraction/<stamp>/`` folder that contains the file, in the
   sub-folders the 2026-12-08 extraction wrote (``sources``, ``motion_sources``, ...);
3. the project's own store under ``Assets/Moxiang/client_sources/`` (filled by
   ``Tools/extract_character_sources.py``; Assets/ is not versioned).
4. the fixed research extraction under ``<legacy>/extracted/Character/`` (read-only), for mod and
   texture files only. The stored creation parts are male; the female w_* parts and their textures
   were only extracted into the research area. Project-local sources always win over this fallback.

If none has it, :func:`require` raises with the full candidate list - a missing source must
never look like a successful empty read.

    from lxj_sources import sources
    sources.mod("m_hair02")            # -> absolute path, or None
    sources.texture("m_hair02")        # -> first of .tif/.dds/.tga/.bmp, or None
"""

import glob
import os

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGACY_STUDY = r"C:\Users\tk\Desktop\moxiang-study"
EXTRACTION_ROOT = os.path.join(PROJECT, "Saved", "CharacterExtraction")
PROJECT_STORE = os.path.join(PROJECT, "Assets", "Moxiang", "client_sources")
RESEARCH_EXTRACTED = os.path.join(LEGACY_STUDY, "extracted")

# Classic checkout layout (research area).
STUDY_FOLDERS = {
    "mod": ("resources/mod",),
    "anm": ("resources/anm",),
    "dds": ("resources/dds",),
    "tga": ("resources/tga",),
    "tif": ("resources/tif",),
    "bmp": ("resources/bmp",),
}

# Current-package extraction layout (Tools/extract_cn2025_pak.py output).
EXTRACTION_FOLDERS = {
    "mod": ("sources", "motion_sources"),
    "anm": ("creation_motion_sources", "motion_sources", "character_motion_sources",
            "titan_sources", "sources"),
    "dds": ("sources", "motion_sources"),
    "tga": ("sources", "motion_sources"),
    "tif": ("sources", "motion_sources"),
    "bmp": ("sources",),
}

TEXTURE_KINDS = {"texture": ("tif", "dds", "tga", "bmp")}


def _study_roots():
    roots = []
    override = os.environ.get("MOXIANG_STUDY")
    if override:
        roots.append(override)
    roots.append(LEGACY_STUDY)
    return roots


def extraction_roots():
    """Newest extraction first; each folder is a complete, read-only unpack."""
    folders = [path for path in glob.glob(os.path.join(EXTRACTION_ROOT, "*")) if os.path.isdir(path)]
    return sorted(folders, reverse=True)


def candidates(kind, name):
    """Every path this file could be at, in priority order."""
    if kind == "texture":
        stem = os.path.splitext(name)[0]
        found = []
        for texture_kind in TEXTURE_KINDS["texture"]:
            found.extend(candidates(texture_kind, stem + "." + texture_kind))
        for texture_kind in TEXTURE_KINDS["texture"]:
            found.append(os.path.join(RESEARCH_EXTRACTED, "Character", stem + "." + texture_kind))
        return found

    folders = EXTRACTION_FOLDERS.get(kind, ())
    study_folders = STUDY_FOLDERS.get(kind, ())

    found = []
    for root in _study_roots():
        for folder in study_folders:
            found.append(os.path.join(root, folder, name))
    for root in extraction_roots():
        for folder in folders:
            found.append(os.path.join(root, folder, name))
    found.append(os.path.join(PROJECT_STORE, kind, name))
    if kind == "mod":
        # Female creation parts (w_body01, w_hair02, ...) live only in the fixed research extraction.
        found.append(os.path.join(RESEARCH_EXTRACTED, "Character", name))
    return found


def find(kind, name):
    for path in candidates(kind, name):
        if os.path.isfile(path):
            return path
    return None


def require(kind, name):
    path = find(kind, name)
    if path:
        return path
    raise FileNotFoundError(
        "%s source %r not found. Looked in:\n  %s\n"
        "The research checkout is gone; unpack the current package into Saved/CharacterExtraction "
        "(or fill Assets/Moxiang/client_sources) before running this tool."
        % (kind, name, "\n  ".join(candidates(kind, name))))


def mod(stem):
    """`m_hair02` or `m_hair02.mod` -> path of the .mod, or None."""
    name = stem if stem.lower().endswith(".mod") else stem + ".mod"
    return find("mod", name)


def anm(stem):
    name = stem if stem.lower().endswith(".anm") else stem + ".anm"
    return find("anm", name)


def texture(stem):
    """Base name -> first existing texture file (TIF, DDS, TGA, BMP), or None."""
    stem = os.path.splitext(stem)[0]
    # Project-local sources first across every texture kind (so a stored .dds still beats a
    # research .tif), then the research extraction fallback.
    for kind in TEXTURE_KINDS["texture"]:
        for path in candidates(kind, stem + "." + kind):
            if os.path.isfile(path):
                return path
    for kind in TEXTURE_KINDS["texture"]:
        path = os.path.join(RESEARCH_EXTRACTED, "Character", stem + "." + kind)
        if os.path.isfile(path):
            return path
    return None


def describe():
    """One-line report of every root, for tool logs."""
    parts = ["study=%s" % (os.environ.get("MOXIANG_STUDY") or LEGACY_STUDY),
             "legacy_exists=%s" % os.path.isdir(LEGACY_STUDY),
             "extractions=%d" % len(extraction_roots())]
    if extraction_roots():
        parts.append("newest=%s" % os.path.basename(extraction_roots()[0]))
    parts.append("store_exists=%s" % os.path.isdir(PROJECT_STORE))
    return "; ".join(parts)


class _Sources:
    mod = staticmethod(mod)
    anm = staticmethod(anm)
    texture = staticmethod(texture)
    find = staticmethod(find)
    require = staticmethod(require)
    candidates = staticmethod(candidates)
    describe = staticmethod(describe)


sources = _Sources()


if __name__ == "__main__":
    import sys

    print(describe())
    if len(sys.argv) >= 3:
        kind, name = sys.argv[1], sys.argv[2]
        path = find(kind, name)
        print(path if path else "MISSING")
        for candidate in candidates(kind, name):
            print("  " + candidate)
