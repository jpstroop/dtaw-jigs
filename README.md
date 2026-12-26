# Woodworking Jigs

3D-printed jigs and fixtures for woodworking, with their FreeCAD drawings:

- [Dovetail markers](#dovetail-markers)
- [Dust port for the Veritas dowel maker](#dust-port-for-the-veritas-dowel-maker)

The files are in [`jigs/`](jigs/), with a folder for each project. Each part is an STL and a STEP file, and the set of four dovetail markers is a 3MF file. The drawings are there too.

## Dovetail markers

Small 3D-printed markers for tracing dovetail lines, in slopes of 1:5, 1:6, 1:7 and 1:8.

Each marker is a flat base that sits on the end of the board, with a tapered plate that hangs down the face. Both sides of the plate are at the slope, which is cut into the front as a label. Overall, a marker is 1 1⁄4″ × 1 1⁄2″ × 2″.

This is a common kind of marker, and I take no credit for the design. I only drew these to accurate slopes.

To print the whole set at once, use [`dovetail_markers.3mf`](jigs/dovetail_markers/dovetail_markers.3mf). It has the four markers, separate from each other, in two rows of two, and takes about 3″ × 3 1⁄2″ (74 × 86 mm) of the plate. It is an OrcaSlicer project with settings for PLA on a Flashforge Creator Pro with a 0.4 mm nozzle, so choose your own printer and settings.

Each marker also has its own files in [`jigs/dovetail_markers/`](jigs/dovetail_markers/), named for the slope: `dovetail_marker_1-8.stl` is the 1:8 marker.

The markers load upside down from how you use them, with their tops on the plate.

### Other slopes

These markers come from a FreeCAD drawing, [`dovetail_marker.fcstd`](jigs/dovetail_markers/dovetail_marker.fcstd). To make another whole slope, such as 1:9, change `slope` in the drawing's `VarSet`, which sets both the taper and the label. The label font is Roboto Medium. If you don't have it, choose another font file in the `ShapeString`'s `Font File` property, or the label will still say 1:7.

For half slopes, use the [`dovetail-marker`](#scripts) script, because the drawing's label is too wide for them. The script makes the same shape, with a smaller label in a serif font. It works for any whole or half slope from 1:3 to 1:20, such as 1:9 or 1:5.5. Other slopes work only if the label fits the plate: 1:7.2 does, but 1:7.25 doesn't.

## Dust port for the Veritas dowel maker

This connects a vacuum hose to the Veritas dowel maker. It bolts to the board that the dowel maker sits on, with the mouth facing the cutter and the hose out the back. Veritas didn't make or endorse it.

- **Hose:** made for a vacuum hose cuff with a 1 1⁄8″ outside diameter (28.8 mm). The cuff pushes into a tapered socket, which grips it.
- **Mounting:** two flanges, each with a slot for a 5⁄16″ bolt. The slots are about 2 3⁄4″ (70 mm) apart, center to center, and run front to back.
- **Overall size:** about 4 3⁄4″ (119.8 mm) wide, 2 3⁄4″ (69.85 mm) high and about 4 5⁄16″ (110 mm) front to back.

The files are in [`jigs/dowel_dust_port/`](jigs/dowel_dust_port/). They come from a FreeCAD drawing, [`dowel_dust_port.fcstd`](jigs/dowel_dust_port/dowel_dust_port.fcstd). The port loads standing on the hose end, with its mouth up.

To try the fit on your hose first, make a test socket with [`dust-port --test-socket`](#scripts). It is only the hose socket on a small foot.

### Other hoses

For a different cuff, measure across the outside in millimeters, change `HOSE_OD` in `src/dtaw_jigs/dust_port/hose_socket.py` to that size, and run [`dust-port`](#scripts). The script's port has a curved flare and side walls that spread apart toward the mouth. In the drawing, both are straight. A new size also moves the slots: they end up farther apart for a bigger cuff and closer together for a smaller one. The largest cuff that works is about 1 3⁄8″ (35 mm), because a bigger tube would hit the dowel maker's mounting bolt.

## Printing

The files are in millimeters. Print at 100%, and leave each part the way it loads. They shouldn't need supports.

## Scripts

The scripts need [PDM](https://pdm-project.org/) and Python 3.14. CadQuery, the CAD library they use, doesn't work with 3.15 yet.

```bash
git clone https://github.com/jpstroop/dtaw-jigs.git
cd dtaw-jigs
pdm install
pdm run dovetail-marker 7
pdm run dovetail-marker 5 6 7 8 --together
pdm run dust-port
pdm run dust-port --test-socket
```

For `dovetail-marker`, the number is the slope, so `7` makes a 1:7 marker. You can give several, such as `5.5 9`. Each slope gets its own files, unless you add `--together`, which writes all of them to one pair, `dovetail_markers.step` and `dovetail_markers.stl`.

For `dust-port`, `--test-socket` makes only the test socket.

Each command writes its STEP and STL files to the current folder, or to another with `--out DIR`. Files of the same name are replaced without asking.

## Development

`pdm run gates` runs every check, and `pdm run test` runs only the tests.

`src/dtaw_jigs/` holds the shared modules, with a folder for each project. Each module covers one concept and has a matching test file in the same folder of `tests/`.

## License

The scripts and the files in `jigs/` are [CC0 1.0](LICENSE). Liberation Serif, the label font `dovetail-marker` uses, is under the [SIL Open Font License 1.1](src/dtaw_jigs/dovetail_markers/LiberationSerif-LICENSE.txt).
