# Dovetail Marking Jigs

Small 3D-printed jigs for tracing dovetail lines, in slopes of 1:5, 1:6, 1:7 and 1:8.

Each jig is a flat base that sits on the end of the board, with a tapered plate that hangs down the face. Both sides of the plate are at the slope, which is cut into the front as a label. Overall, a jig is 1 1⁄4″ × 1 1⁄2″ × 2″.

This is a common kind of jig, and I take no credit for the design. I only drew these to accurate slopes.

The jigs are for tracing lines only. Don't use them to guide a saw or chisel.

## Printing

I haven't printed this version yet. If you're making a set, print one first and check it.

The files are in [`jigs/`](jigs/), an STL and a STEP file for each slope: `dovetail_jig_1-8.stl` is the 1:8 jig.

- The files are in millimeters. Print at 100%.
- Leave the jig the way it loads. It is upside down from how you use it, with the top of the jig on the plate, and shouldn't need supports.

## Other slopes

`dovetail_jig.py` makes a jig for any whole or half slope from 1:3 to 1:20, such as 1:9 or 1:5.5. Other slopes work only if the label fits the plate: 1:7.2 does, but 1:7.25 doesn't.

It needs Python 3.11 to 3.14. CadQuery, the CAD library it uses, has no build for 3.15 yet.

```bash
git clone https://github.com/jpstroop/dtaw-jigs.git
cd dtaw-jigs
pip install -r requirements.txt
python dovetail_jig.py 7
```

The number is the slope, so `7` makes a 1:7 jig. You can give several, such as `5.5 9`.

It writes `dovetail_jig_1-7.step` and `dovetail_jig_1-7.stl` to the current folder, or to another with `--out DIR`. Files of the same name are replaced without asking.

## Development

To run the tests, `pip install -r requirements-dev.txt`, then `python -m pytest`.

## License

The script and the jig files are [CC0 1.0](LICENSE). The label font, Liberation Serif, is under the [SIL Open Font License 1.1](font/LiberationSerif-LICENSE.txt).
