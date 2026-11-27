"""Package marker and registration object for the LingXuJie editor tools.

The Registration object is created here rather than in init_unreal.py so the package can be
imported and reloaded without re-registering - reloading a module that constructs a Registration
inside init_unreal would try to register the same toolset twice.
"""

from toolset_registry.registration import Registration

from . import level_ops

_registration = Registration([level_ops.LingXuJieTools])
