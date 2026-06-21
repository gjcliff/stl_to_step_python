import time
import logging
import argparse
from pathlib import Path

import FreeCAD  # noqa: E402, F401
import Mesh
import Part

logger = logging.getLogger(__name__)

DEFAULT_DECIMATE_FACETS = 20000
DEFAULT_SHAPE_TOLERANCE = 0.1


def repair_mesh(mesh):
    before = mesh.CountFacets
    mesh.removeDuplicatedPoints()
    mesh.removeDuplicatedFacets()
    mesh.removeFoldsOnSurface()
    mesh.harmonizeNormals()
    mesh.removeNonManifoldPoints()
    logger.debug("repair: %s -> %s facets", before, mesh.CountFacets)


def mesh_to_solid(mesh, shape_tolerance):
    shape = Part.Shape()
    shape.makeShapeFromMesh(mesh.Topology, shape_tolerance)
    logger.debug("stage 1 (raw shape) isValid: %s", shape.isValid())

    solid = Part.makeSolid(shape)
    logger.debug("stage 2 (makeSolid) isValid: %s", solid.isValid())

    solid = solid.removeSplitter()
    logger.debug("stage 3 (removeSplitter) isValid: %s", solid.isValid())

    solid.sewShape()
    logger.debug("stage 4 (sewShape) isValid: %s", solid.isValid())

    return solid


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="outputs/output.step")
    parser.add_argument("--facets", type=int, default=DEFAULT_DECIMATE_FACETS)
    parser.add_argument("--full-resolution", action="store_true")
    parser.add_argument("--shape-tolerance", type=float, default=DEFAULT_SHAPE_TOLERANCE)
    parser.add_argument("--no-repair", action="store_true", help="skip mesh repair step")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(message)s",
    )

    input_path = Path(__file__).parent / args.input
    mesh = Mesh.Mesh(str(input_path))
    logger.debug("facets=%s points=%s", mesh.CountFacets, mesh.CountPoints)
    logger.debug("pre-repair isSolid: %s", mesh.isSolid())

    if not args.no_repair:
        repair_mesh(mesh)
        logger.debug("post-repair isSolid: %s", mesh.isSolid())

    if not args.full_resolution and mesh.CountFacets > args.facets:
        before = mesh.CountFacets
        mesh.decimate(args.facets)
        logger.info("decimated: %s -> %s facets", before, mesh.CountFacets)
        logger.debug("post-decimate isSolid: %s", mesh.isSolid())

    start = time.perf_counter()
    solid = mesh_to_solid(mesh, args.shape_tolerance)
    logger.info("converted in %.1fs (tolerance=%s)", time.perf_counter() - start, args.shape_tolerance)

    if not solid.isValid():
        logger.warning("solid failed validity check -- expect import errors downstream")

    output_path = Path(__file__).parent / args.output
    solid.exportStep(str(output_path))
    logger.info("saved %s", output_path)


if __name__ == "__main__":
    main()
