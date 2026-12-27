"""Is the Shipping package (what the launcher starts) newer than the project inputs it was cooked from?

LXJ-572 root cause of "我启动后灯笼还是乱的": the launcher starts
Saved/Package/Shipping/Windows/... which was cooked at 17:57, while the 103 visual fixes landed in
Content/*.uasset at 19:33..20:16. The editor and PIE showed the fixed scene, but the launcher kept
showing the old cooked assets. An asset change is only in the launcher's client after a re-cook.

    py Tools/check_package_freshness.py            # Shipping
    py Tools/check_package_freshness.py --config Development
    # -> PACKAGE FRESH: ...            (exit 0)
    # -> PACKAGE STALE: ...            (exit 1; run Tools/Package.ps1 -Config Shipping)

It compares mtimes only (cheap, local): the newest .uasset/.umap under Content/, Config/*.ini,
Source/**/*.{cpp,h,cs}, the .uproject and Plugins/**/*.uplugin against the newest file in the
package's Content/Paks. It does not prove the cooked bytes equal the sources; it catches the
"changed the assets after the cook" case. Keep this file ASCII-only.
"""
import argparse
import datetime
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUFFIXES = {
    "Content": {".uasset", ".umap", ".uexp", ".ubulk"},
    "Config": {".ini"},
    "Source": {".cpp", ".h", ".cs", ".inl"},
    "Plugins": {".cpp", ".h", ".cs", ".uplugin", ".uasset", ".umap"},
}
TOP_FILES = ("LingXuJie.uproject",)


def fmt(t):
    return datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S")


def newest_inputs():
    newest = (0.0, "")
    count = 0
    for folder, suffixes in SUFFIXES.items():
        base = os.path.join(ROOT, folder)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in ("Intermediate", "Saved", "Binaries", "DerivedDataCache")]
            for name in filenames:
                if os.path.splitext(name)[1].lower() not in suffixes:
                    continue
                path = os.path.join(dirpath, name)
                try:
                    mtime = os.path.getmtime(path)
                except OSError:
                    continue
                count += 1
                if mtime > newest[0]:
                    newest = (mtime, path)
    for name in TOP_FILES:
        path = os.path.join(ROOT, name)
        if os.path.isfile(path):
            mtime = os.path.getmtime(path)
            count += 1
            if mtime > newest[0]:
                newest = (mtime, path)
    return newest, count


def newest_pak(config):
    paks = os.path.join(ROOT, "Saved", "Package", config, "Windows", "LingXuJie", "Content", "Paks")
    newest = (0.0, "")
    if os.path.isdir(paks):
        for name in os.listdir(paks):
            path = os.path.join(paks, name)
            if os.path.isfile(path):
                mtime = os.path.getmtime(path)
                if mtime > newest[0]:
                    newest = (mtime, path)
    return newest, paks


def low_integrity_paths(config):
    """LXJ-601: Windows runs an executable that carries a Low mandatory label at Low integrity.

    A Low-integrity game is denied writes to %LOCALAPPDATA%/LingXuJie/Saved (no-write-up), so
    SaveGameToSlot fails and the roster never reaches disk. The label is inherited from the
    workspace root, so check the root and both executables the owner launches.
    Returns [(path, label)] for every path whose mandatory label is Low.
    """
    if os.name != "nt":
        return []
    candidates = [
        ROOT,
        os.path.join(ROOT, "Launcher", "LXJLauncher.exe"),
        os.path.join(ROOT, "Saved", "Package", config, "Windows", "LingXuJie.exe"),
        os.path.join(ROOT, "Saved", "Package", config, "Windows", "LingXuJie", "Binaries", "Win64",
                     "LingXuJie-Win64-Shipping.exe"),
    ]
    low = []
    for path in candidates:
        if not os.path.exists(path):
            continue
        try:
            out = subprocess.run(["icacls", path], capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        for line in out.splitlines():
            if "Mandatory Label" in line:
                label = line.strip()
                if "Low Mandatory Level" in label or "Untrusted Mandatory Level" in label:
                    low.append((path, label))
                break
    return low


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="Shipping")
    args = parser.parse_args(argv)
    (pkg_t, pkg_path), paks = newest_pak(args.config)
    (in_t, in_path), count = newest_inputs()
    rel = lambda p: os.path.relpath(p, ROOT).replace("\\", "/") if p else "(none)"
    print("package   : %s  %s" % (fmt(pkg_t) if pkg_t else "(missing)", rel(pkg_path)))
    print("newest in : %s  %s" % (fmt(in_t) if in_t else "(none)", rel(in_path)))
    print("inputs scanned: %d files (Content/Config/Source/Plugins/.uproject)" % count)
    if not pkg_t:
        print("PACKAGE STALE: no %s package found - run Tools/Package.ps1 -Config %s" % (args.config, args.config))
        return 1
    if in_t > pkg_t + 1.0:
        age = (in_t - pkg_t) / 60.0
        print("PACKAGE STALE: an input is %.1f min newer than the cooked paks - the launcher would run "
              "the old assets; run Tools/Package.ps1 -Config %s, then re-check this" % (age, args.config))
        return 1
    low = low_integrity_paths(args.config)
    if low:
        for path, label in low:
            print("LOW INTEGRITY: %s  [%s]" % (rel(path), label))
        print("PACKAGE UNUSABLE: a Low-integrity executable cannot write %%LOCALAPPDATA%%\\LingXuJie\\Saved, "
              "so the launcher client cannot save the character roster (LXJ-601). Fix the inherited label: "
              "icacls \"%s\" /setintegritylevel \"(OI)(CI)M\"" % ROOT)
        return 2
    print("PACKAGE FRESH: the %s paks are newer than all scanned inputs (by %.1f min)" % (
        args.config, (pkg_t - in_t) / 60.0 if in_t else 0.0))
    print("INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)")
    print("NOTE: mtime check only; does not prove the cooked bytes equal the sources.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
