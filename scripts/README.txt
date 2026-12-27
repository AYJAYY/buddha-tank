Rebuild and test pieces (writes stl\, then slices with a copy of the owner's PETG presets):
  python scripts\verify.py 2 7        (piece numbers 1-14; use Blender's bundled Python 3.10)
Renders:
  blender -b --python scripts\look.py -- 02_ruined_gateway front back
  blender -b --python scripts\lineup.py -- catalogue      (or blend, or a layout named in layouts.py)
The scripts need manifold3d 4.0.0, which is not stored in the repository. From the project folder, with Blender's bundled Python 3.10:
  python -m pip install --target scripts\vendor manifold3d==4.0.0
