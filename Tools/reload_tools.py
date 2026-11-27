"""Reload this project's Python toolset inside the running editor.

This is the console-command fallback for `LingXuJieTools.reload_tools()`: use it once to bootstrap
the in-editor reload path, then prefer the tool.

    py "Tools/reload_tools.py"

Why it is needed: `Content/Python/init_unreal.py` registers the toolset once at editor startup, so
edits to `level_ops.py` are invisible until the module is reloaded and the class re-registered.
The engine does not need a restart for that - UToolsetRegistrySubsystem broadcasts
OnToolsetRegistered and the MCP plugin re-registers its adapters on that event
(ModelContextProtocolEditor.cpp). Restarting was only ever a workaround for not being able to run
this code.
"""

import importlib

import unreal
from toolset_registry.registration import Registration

import lingxujie_tools


def log(text):
    unreal.log("[LingXuJie] TOOLS: %s" % text)


def main():
    old = getattr(lingxujie_tools, "_registration", None)
    if old is not None:
        old.unregister()
        log("unregistered the previous classes")

    module = importlib.reload(lingxujie_tools.level_ops)
    lingxujie_tools._registration = Registration([module.LingXuJieTools])
    registered = lingxujie_tools._registration.register()
    log("reloaded %s, register -> %s" % (module.__name__, registered))
    log("TOOLS: reloaded")


main()
