"""Editor operations for LingXuJie, exposed to AI agents through the Toolset Registry.

These exist because the console-typing path fails for structural reasons: a modal dialog, a
window losing focus, or the editor minimised all break it, and three of the last four gotchas
came from exactly that. Registering the same operations as tools removes the dependency on the
UI entirely - the tool call runs the code directly.

Play-in-editor control comes from ULevelEditorSubsystem, whose header declares
EditorRequestEndPlay and IsInPlayInEditor; a running session blocks level creation, so the
rebuild stops it first.

Registered from Content/Python/init_unreal.py at editor startup. After changing this file, reload
the package and run the console command ModelContextProtocol.RefreshTools.
"""

import importlib
import os
import sys

import toolset_registry
import unreal

# The level builder lives in Tools/ rather than inside this package, because that is where
# build_level.py already expects to find its own siblings.
TOOLS_DIR = os.path.join(unreal.Paths.project_dir(), "Tools")
DEFAULT_VIEW = (8950.0, -6200.0, 3900.0, 0.0, -2.0)


def _ensure_tools_on_path():
    if TOOLS_DIR not in sys.path:
        sys.path.insert(0, TOOLS_DIR)


@unreal.uclass()
class LingXuJieTools(unreal.ToolsetDefinition):
    """Editor operations for the LingXuJie project: rebuild the level, move the viewport camera,
    read the log, list actors.

    Use these instead of typing Python into the editor console. Every operation runs the code
    directly, so dialogs, focus and window state cannot break it.
    """

    @toolset_registry.tool_call
    @staticmethod
    def run_python(code: str) -> str:
        """Run Python in the editor process and return whatever it printed.

        The console (`py "file.py"`) is the other way to run Python here, and it silently does
        nothing whenever a dialog takes focus or the editor is busy - it failed twice today for
        exactly that reason. Running in-process removes that failure mode.

        Args:
            code: Python source. Use print() for anything worth returning.

        Returns:
            The printed text, or "ERROR:" followed by the traceback.
        """
        import contextlib
        import io
        import traceback

        buffer = io.StringIO()
        namespace = {"unreal": unreal, "__name__": "__mcp__"}
        try:
            with contextlib.redirect_stdout(buffer):
                exec(compile(code, "<mcp>", "exec"), namespace)  # noqa: S102 - editor-only tool
        except SystemExit as exit_signal:
            # SystemExit is how the tools' scripts leave cleanly with a message ("raise SystemExit('cannot
            # load ...')"). Letting it escape made the toolset wrapper log a full "Script Msg: Traceback",
            # which log_scan classifies as a hard failure and cannot excuse by count (measured 2026-12-01).
            return "EXIT: %s" % (exit_signal.code,)
        except Exception:  # noqa: BLE001 - the caller wants the traceback, not a raised error
            return "ERROR:\n" + traceback.format_exc()
        return buffer.getvalue() or "(no output)"

    @toolset_registry.tool_call
    @staticmethod
    def level_stats() -> str:
        """Report what the level contains: actors, triangles, materials, Nanite and collision.

        Every audit so far needed a throwaway script to answer "how big is this really". These
        are the numbers that decide whether collision or Nanite work is worth doing, so they
        should be one call and identical every time.

        Returns:
            A one-line summary plus the per-class breakdown.
        """
        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        static = [a for a in actors if isinstance(a, unreal.StaticMeshActor)]
        subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        triangles = 0
        nanite = 0
        simple = 0
        materials = set()
        for actor in static:
            component = actor.static_mesh_component
            mesh = component.static_mesh
            if mesh is None:
                continue
            triangles += mesh.get_num_triangles(0)
            try:
                if subsystem.get_nanite_settings(mesh).get_editor_property("enabled"):
                    nanite += 1
            except Exception:  # noqa: BLE001 - a mesh without Nanite settings is not an error
                pass
            try:
                if subsystem.get_simple_collision_count(mesh) > 0:
                    simple += 1
            except Exception:  # noqa: BLE001
                pass
            for index in range(mesh.get_num_sections(0)):
                material = component.get_material(index)
                if material is not None:
                    materials.add(material.get_path_name())
        return (
            "actors=%d static_meshes=%d triangles_lod0=%d materials=%d nanite=%d "
            "simple_collision=%d"
            % (len(actors), len(static), triangles, len(materials), nanite, simple))

    @toolset_registry.tool_call
    @staticmethod
    def reload_tools() -> str:
        """Reload this module and re-register it, without restarting the editor.

        The toolset registry notifies the MCP server when a toolset registers
        (ModelContextProtocolEditor.cpp subscribes to OnToolsetRegistered), so the new tools show
        up on the next call. Only the Python half is covered - C++ changes still need Live Coding.

        Returns:
            Whether the registry accepted the reloaded toolset.
        """
        import lingxujie_tools  # noqa: PLC0415
        from toolset_registry.registration import Registration  # noqa: PLC0415

        lingxujie_tools._registration.unregister()
        module = importlib.reload(lingxujie_tools.level_ops)
        lingxujie_tools._registration = Registration([module.LingXuJieTools])
        registered = lingxujie_tools._registration.register()
        return "reloaded, registered=%s" % registered

    @toolset_registry.tool_call
    @staticmethod
    def rebuild_level() -> str:
        """Rebuild the current level, then reset the viewport to the default observation point.

        Ends any play-in-editor session first, since a running one blocks level creation.
        Reloads the builder modules so edited code takes effect: the editor caches imported
        modules, and a stale one produces the old behaviour with nothing in the log to say so.

        Returns:
            A summary with the actor count and the camera position after the reset.
        """
        level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if level_editor.is_in_play_in_editor():
            level_editor.editor_request_end_play()
            unreal.log("[LingXuJie] TOOL: ended play-in-editor before rebuilding")

        _ensure_tools_on_path()
        module = sys.modules.get("build_moxiang_map")
        if module is not None:
            importlib.reload(module)

        # build_level.py calls main() at module scope, so importing or reloading it *is* the
        # rebuild. Reloading it here, importing it again and then calling main() ran the whole
        # build three times - six minutes per rebuild, long enough that the MCP call timed out
        # while the work had actually finished. One path, one build.
        if "build_level" in sys.modules:
            importlib.reload(sys.modules["build_level"])
        else:
            import build_level  # noqa: PLC0415  (must import after the path is set)

        level_editor.save_current_level()

        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        view = LingXuJieTools.reset_view(*DEFAULT_VIEW)
        return "rebuilt: %d actors; %s" % (len(actors), view)

    @toolset_registry.tool_call
    @staticmethod
    def reset_view(x: float = 8950.0, y: float = -6200.0, z: float = 3900.0,
                   yaw: float = 0.0, pitch: float = -2.0) -> str:
        """Move the editor viewport camera to a position and orientation.

        This moves the real camera. EditorAppToolset's CaptureViewport with a captureTransform
        does not: it renders one frame from a temporary transform and leaves the editor camera
        where it was, which makes a change look correct in a screenshot while the human still
        sees the inside of a wall.

        Args:
            x: World X, centimetres.
            y: World Y, centimetres.
            z: World Z, centimetres.
            yaw: Degrees about the vertical axis; 0 looks along +X.
            pitch: Degrees above or below the horizon.

        Returns:
            The position the subsystem reports back, which is the confirmation the move landed.
        """
        subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        rotation = unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0)
        rotation.pitch = pitch
        rotation.yaw = yaw
        subsystem.set_level_viewport_camera_info(unreal.Vector(x, y, z), rotation)

        actual_location, actual_rotation = subsystem.get_level_viewport_camera_info()
        return "camera at %.0f, %.0f, %.0f yaw %.0f pitch %.0f" % (
            actual_location.x, actual_location.y, actual_location.z,
            actual_rotation.yaw, actual_rotation.pitch)

    @toolset_registry.tool_call
    @staticmethod
    def get_view() -> str:
        """Report where the editor viewport camera currently is.

        Returns:
            Position and orientation, for comparison against where it is supposed to be.
        """
        subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        location, rotation = subsystem.get_level_viewport_camera_info()
        return "%.0f, %.0f, %.0f yaw %.0f pitch %.0f" % (
            location.x, location.y, location.z, rotation.yaw, rotation.pitch)

    @toolset_registry.tool_call
    @staticmethod
    def list_actors(prefix: str = "") -> list[str]:
        """List the actors in the current level.

        Args:
            prefix: Return only actors whose label starts with this. Empty returns all.

        Returns:
            One string per actor, formatted as "label (class)", sorted.
        """
        subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        rows = []
        for actor in subsystem.get_all_level_actors():
            label = actor.get_actor_label()
            if prefix and not label.startswith(prefix):
                continue
            rows.append("%s (%s)" % (label, actor.get_class().get_name()))
        return sorted(rows)

    @toolset_registry.tool_call
    @staticmethod
    def read_log(pattern: str = "LingXuJie", max_entries: int = 30) -> list[str]:
        """Read the newest engine log lines containing a substring.

        Reads the log file the editor writes rather than the in-memory buffer, which Python
        cannot reach. Cheaper and quieter than opening the Output Log window.

        Args:
            pattern: Substring to match, case-insensitive.
            max_entries: How many of the newest matching lines to return.

        Returns:
            The matching lines, oldest first.
        """
        log_path = os.path.join(unreal.Paths.project_saved_dir(), "Logs", "LingXuJie.log")
        if not os.path.exists(log_path):
            raise FileNotFoundError("no log at %s" % log_path)

        needle = pattern.lower()
        matches = []
        with open(log_path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if needle in line.lower():
                    matches.append(line.rstrip())
        return matches[-max_entries:]
