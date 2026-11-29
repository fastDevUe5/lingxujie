"""Editor startup hook: register this project's toolsets with the Toolset Registry.

The editor runs this file automatically for any project that has a Content/Python folder. The
registration puts the tools below into whatever reads the registry - currently Unreal MCP, so an
AI agent sees them as callable tools alongside the ones the engine ships.

If registration fails, the editor still starts; the tools simply will not appear. Check the log
for a line starting [LingXuJie] TOOLS.
"""

import unreal

try:
    from lingxujie_tools import _registration

    _registered = _registration.register()
    unreal.log("[LingXuJie] TOOLS: registration returned %s" % _registered)
except Exception as error:  # noqa: BLE001 - a broken toolset must not stop the editor
    unreal.log_error("[LingXuJie] TOOLS: registration failed: %s" % error)

# Data validation rules (Content/Python/lingxujie_tools/validators.py). Epic's plugin gathers C++ and
# Blueprint validators at editor start but python ones have to register themselves, which is this.
try:
    from lingxujie_tools import validators

    _validators = validators.register()
    unreal.log("[LingXuJie] VALIDATORS: registered %d (rules: bucket texture, bucket masked, "
               "texture budget)" % _validators)
except Exception as error:  # noqa: BLE001 - validation must never block the editor
    unreal.log_error("[LingXuJie] VALIDATORS: registration failed: %s" % error)
