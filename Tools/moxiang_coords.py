"""The one place that knows how client coordinates map into Unreal.

Everything that converts a position, a rotation or a ground sample must call this module instead of
writing the arithmetic again. The ground phase taught the lesson: the bug was never "mirroring",
it was that the conversion lived inline in several tools, each with its own idea of which axis was
up, which way the UV ran and whether the space was left- or right-handed.

Contract (client space is Y-up, centimetres):

    UE = (x, -z, y)

That single mapping drives:
    * props        - map_objects.csv row  ->  actor location / rotation
    * ground       - cell-local UV + D3D mirror + the four direction matrices (see ground_uv)
    * terrain      - terrain_height(x, z) lookups

Rules for new code:
    * never write `(x, -z, y)`, `-90`, or `1 - v` outside this file;
    * a domain that needs its own local convention (ground UV, prop material slots) documents it
      here next to the function that applies it.
"""

import math

import unreal

# Client basis: X right, Y up, Z into the screen. Unreal: X forward, Y right, Z up.
# The mapping below is the only basis change in the project.
AXIS_NOTE = "client (x, y up, z) -> unreal (x, -z, y)"


def to_ue_point(point):
    """Client centimetres -> Unreal centimetres."""
    return unreal.Vector(float(point[0]), -float(point[2]), float(point[1]))


def to_ue_location(x, y, z):
    return to_ue_point((x, y, z))


def ue_to_client(point):
    """Inverse, for diagnostics."""
    return (float(point.x), float(point.z), -float(point.y))


def quat_from_client(row):
    """Rotation from a map_objects.csv row, i.e. the client quaternion in the client basis."""
    quaternion = unreal.Quat(float(row["rot_x"]), float(row["rot_y"]),
                             float(row["rot_z"]), float(row["rot_w"]))
    quaternion = quaternion.get_normalized()
    basis = unreal.Quat(0.5 * math.sqrt(2.0), 0.0, 0.0, 0.5 * math.sqrt(2.0))  # +90 about X
    return (basis * quaternion * basis.inverse()).rotator()


def ground_uv(x, z, cell_x, cell_z, tile_size):
    """Cell-local ground UV, the convention the client uses.

    u = (x - cell_x) / tileSize, v = (z - cell_z) / tileSize, sampled with D3DTADDRESS_MIRROR on
    both axes and rotated by one of four matrices (dir 0..3). Using a global uv * 256 here is what
    produced the jigsaw ground; keep this function as the only place that computes it.
    """
    return ((x - cell_x) / tile_size, (z - cell_z) / tile_size)


def terrain_height(x, z):
    """Height field sample, in centimetres (client XZ)."""
    import build_moxiang_map

    return build_moxiang_map.terrain_height(x, z)
