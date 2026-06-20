import argparse
from pathlib import Path

import Mesh
import Part


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=None, help="Path to input file (.stl)")
    parser.add_argument(
        "--output", default=None, help="Name of the output file (.step)"
    )
    args = parser.parse_args()
    # load the STL as a mesh
    mesh = Mesh.Mesh(Path(__file__).parent / str(args.input))

    # convert mesh facets into a BREP shape
    shape = Part.Shape()
    shape.makeShapeFromMesh(
        mesh.Topology, 0.1
    )  # second arg = tolerance (angle/distance, in mm-ish units)

    solid = Part.makeSolid(shape)
    assert solid is not None
    solid = (
        solid.removeSplitter()
    )  # optional: try to merge coplanar/adjacent faces for cleanliness

    solid.exportStep(Path(__file__).parent / str(args.output))


if __name__ == "__main__":
    main()
