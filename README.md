# Woodworking Jigs

3D-printed jigs and fixtures for woodworking, with the scripts that make them:

- [Dovetail markers](#dovetail-markers)
- [Dust port for the Veritas dowel maker](#dust-port-for-the-veritas-dowel-maker)

The files to print are in [`jigs/`](jigs/), each as an STL and a STEP file.

## Dovetail markers

Small 3D-printed markers for tracing dovetail lines, in slopes of 1:5, 1:6, 1:7 and 1:8.

Each marker is a flat base that sits on the end of the board, with a tapered plate that hangs down the face. Both sides of the plate are at the slope, which is cut into the front as a label. Overall, a marker is 1 1⁄4″ × 1 1⁄2″ × 2″.

This is a common kind of marker, and I take no credit for the design. I only drew these to accurate slopes.

The markers are for tracing lines only. Don't use them to guide a saw or chisel.

To print the whole set at once, use [`dovetail_markers.stl`](jigs/dovetail_markers.stl). It has the four markers, separate from each other, in two rows of two, and takes about 74 × 87 mm (3″ × 3 1⁄2″) of the plate. Each marker also has its own file, named for the slope: `dovetail_marker_1-8.stl` is the 1:8 marker.

I haven't printed this version yet. If you're making a set, print one first and check it.

The markers load upside down from how you use them, with their tops on the plate.

### Other slopes

[`src/dovetail_marker.py`](#scripts) makes a marker for any whole or half slope from 1:3 to 1:20, such as 1:9 or 1:5.5. Other slopes work only if the label fits the plate: 1:7.2 does, but 1:7.25 doesn't.

## Dust port for the Veritas dowel maker

This connects a vacuum hose to the Veritas dowel maker. It bolts to the board that the dowel maker sits on, with the mouth facing the cutter and the hose out the back. Veritas didn't make or endorse it.

My original print of this port works. I've since rebuilt the files, and I haven't printed the new ones yet.

- **Hose:** made for a hose cuff 28.8 mm across the outside, about 1 1⁄8″. The cuff pushes into a tapered socket, which grips it.
- **Mounting:** two flanges, each with a slot for a 5⁄16″ bolt. The slots are 70 mm apart, center to center, and run front to back.
- **Overall size:** 119.8 mm wide, 69.85 mm high and 110 mm front to back.

Print `dowel_dust_port_test_socket.stl` first and try it on your hose. It is only the hose socket on a small foot. The whole port is `dowel_dust_port.stl`. Both load standing on the hose end, and the port's mouth is up.

### Other hoses

For a different cuff, measure across the outside in millimeters, change `HOSE_OD` in `src/dust_port_socket.py` to that size, and make new files with [`src/dowel_dust_port.py`](#scripts). This also moves the slots: they end up farther apart for a bigger cuff and closer together for a smaller one. The largest cuff that works is about 35.6 mm, because a bigger tube would hit the dowel maker's mounting bolt.

## Printing

The files are in millimeters. Print at 100%, and leave each part the way it loads. They shouldn't need supports.

## Scripts

The scripts need [PDM](https://pdm-project.org/) and Python 3.14. CadQuery, the CAD library they use, doesn't work with 3.15 yet.

```bash
git clone https://github.com/jpstroop/dtaw-jigs.git
cd dtaw-jigs
pdm install
pdm run python src/dovetail_marker.py 7
pdm run python src/dovetail_marker.py 5 6 7 8 --together
pdm run python src/dowel_dust_port.py
pdm run python src/dowel_dust_port.py --test-socket
```

For `dovetail_marker.py`, the number is the slope, so `7` makes a 1:7 marker. You can give several, such as `5.5 9`. Each slope gets its own files, unless you add `--together`, which writes all of them to one pair, `dovetail_markers.step` and `dovetail_markers.stl`.

For `dowel_dust_port.py`, `--test-socket` makes only the test socket.

Each script writes its STEP and STL files to the current folder, or to another with `--out DIR`. Files of the same name are replaced without asking.

## Development

`pdm run gates` runs every check, and `pdm run test` runs only the tests.

Each module in `src/` covers one concept and has a matching test file in `tests/`.

## License

The scripts and the jig files are [CC0 1.0](LICENSE). The dovetail markers' label font, Liberation Serif, is under the [SIL Open Font License 1.1](font/LiberationSerif-LICENSE.txt).
