import argparse
import logging
import time
from pathlib import Path

import FreeCAD  # noqa: E402, F401
import Mesh
import Part

logger = logging.getLogger(__name__)

# tolerance for mesh -> shape conversion. lower = higher quality, slower.
SHAPE_TOLERANCE = 0.1

# default target facet count when simplifying. each mesh triangle becomes
# one STEP face, so fewer facets means much faster conversion and smaller
# output, at some cost to geometric fidelity.
DEFAULT_DECIMATE_FACETS = 20000


def mesh_to_solid(mesh):
    shape = Part.Shape()
    shape.makeShapeFromMesh(mesh.Topology, SHAPE_TOLERANCE)
    shape = shape.removeSplitter()

    if shape.isValid():
        return Part.Solid(shape)

    logger.debug("shape invalid after removeSplitter, falling back to makeSolid")
    return Part.makeSolid(shape)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to input file (.stl)")
    parser.add_argument("--output", default="output.step", help="Output file (.step)")
    parser.add_argument(
        "--facets",
        type=int,
        default=DEFAULT_DECIMATE_FACETS,
        metavar="N",
        help=f"target facet count before conversion (default {DEFAULT_DECIMATE_FACETS}). "
        "lower = faster/smaller, less detail.",
    )
    parser.add_argument(
        "--full-resolution",
        action="store_true",
        help="skip decimation, keep full mesh detail (slower, larger output)",
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(message)s",
    )

    input_path = Path(__file__).parent / "inputs" / args.input
    mesh = Mesh.Mesh(str(input_path))
    logger.debug("facets=%s points=%s", mesh.CountFacets, mesh.CountPoints)

    if not mesh.isSolid():
        logger.warning(
            "mesh is not watertight -- conversion may produce faulty geometry"
        )

    if not args.full_resolution and mesh.CountFacets > args.facets:
        before = mesh.CountFacets
        mesh.decimate(args.facets)
        logger.info("decimated: %s -> %s facets", before, mesh.CountFacets)

    start = time.perf_counter()
    solid = mesh_to_solid(mesh)
    logger.info("converted in %.1fs", time.perf_counter() - start)

    if not solid.isValid():
        logger.warning("solid failed validity check -- expect import errors downstream")

    output_path = Path(__file__).parent / "outputs" / args.output
    solid.exportStep(str(output_path))
    logger.info("saved %s", output_path)


if __name__ == "__main__":
    main()
