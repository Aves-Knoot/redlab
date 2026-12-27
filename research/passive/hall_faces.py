"""Check the six faces of each passage cell in an exact settled block grid."""

from itertools import product
from rig import require
from perimeter import STONE, QUARTZ


def enclosed_faces(grid, panel, depth, closed, *, left=2, bottom=3):
    """Count air-to-wall unit faces. Only the two exterior mouths may be open.

    The input grid omits air. For a sightline starting within the passage
    and crossing a voxel face, the first boundary is a mouth or an opaque
    panel. This says nothing about eyes outside the tunnel, rendering at a
    shared edge, entities, or visibility during motion.
    """
    require(panel in (STONE, QUARTZ), "unknown panel opacity")
    require(depth >= 3 and depth % 2 == 1, "missing approach")
    mid = depth // 2
    cells = {
        (x, y, z)
        for x, y, z in product(
            range(left, left + 3), range(bottom, bottom + 3), range(depth)
        )
        if not (closed and z == mid)
    }
    require(cells.isdisjoint(grid), "obstructed sightline")
    faces = 0
    for x, y, z in cells:
        for dx, dy, dz in (
            (-1, 0, 0),
            (1, 0, 0),
            (0, -1, 0),
            (0, 1, 0),
            (0, 0, -1),
            (0, 0, 1),
        ):
            neighbor = (x + dx, y + dy, z + dz)
            if neighbor in cells or not 0 <= z + dz < depth:
                continue
            require(
                grid.get(neighbor) == panel,
                f"exposed hallway face from {(x, y, z)} at {neighbor}",
            )
            faces += 1
    expected = 12 * (depth - 1) + 18 if closed else 12 * depth
    require(faces == expected, "face count")
    return faces
