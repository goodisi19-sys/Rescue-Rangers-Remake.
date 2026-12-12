#!/usr/bin/env python3
"""ROM-free independent check of the runtime verifier's PNG pixel decoding."""
import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from PIL import Image
from verify_pal_runtime_route import _capture_writer

with tempfile.TemporaryDirectory() as d:
 capture,paths=_capture_writer(Path(d))
 # libretro XRGB8888=1: a uniformly red 256x240 source, little endian B,G,R,X.
 capture(700,bytes((0,0,255,0))*256*240,256,240,1024,1)
 im=Image.open(paths[0]);actual=im.getpixel((0,0))
 print(json.dumps(dict(pixel_format=1,expected_rgb=[255,0,0],actual_rgb=actual,
   matches=actual==(255,0,0),scope='synthetic decoding probe, not gameplay')))
