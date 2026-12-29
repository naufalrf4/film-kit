import json
import shutil
import subprocess
import unittest
from pathlib import Path

from filmkit.plan import render_settings

PROFILE = dict(display="sRGB", view="AgX", look="AgX - Medium High Contrast", exposure=-0.25, gamma=1)


class ColorProfile(unittest.TestCase):
    def test_explicit_and_legacy(self):
        opts = render_settings(dict(render=dict(samples=32)), {})
        self.assertEqual(opts, dict(samples=32, engine="CYCLES", seed=0))
        for change in (
            dict(color={}),
            dict(color=dict(PROFILE, gamma=0)),
            dict(color=dict(PROFILE, exposure=float("nan"))),
            dict(denoise="yes"),
            dict(seed=-1),
        ):
            with self.assertRaises(ValueError):
                render_settings(dict(render=change), {})
        self.assertEqual(render_settings(dict(render=dict(color=PROFILE)), {})["color"], PROFILE)

    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_scene_profile_and_drift(self):
        script = """
import bpy,json,sys
sys.path.insert(0,str(__import__('pathlib').Path.cwd()))
from modules.blender.rendering.quality import configure,verify_bake
p=json.loads(sys.argv[-1])
s=configure(dict(render=dict(engine='CYCLES',device='CPU',color=p,seed=3,denoise=False,samples=4),fps=25,width=120,height=240))
assert not s.cycles.use_denoising
verify_bake(s,dict(color=p))
for expected in (dict(color=dict(p,gamma=2)),dict(strict=True,camera='not-baked')):
    try:
        verify_bake(s,expected)
    except ValueError: pass
    else: raise AssertionError('Uncaught drift')
s.render.use_stamp=True
try:
    verify_bake(s,dict(strict=True))
except ValueError as e: assert 'burn-ins' in str(e)
else: raise AssertionError('Burn-ins on a production shot')
from modules.blender.rendering.quality import _copy_png
from io import BytesIO
import zlib
def chunk(kind,data):
    return len(data).to_bytes(4,"big")+kind+data+zlib.crc32(kind+data).to_bytes(4,"big")
header=bytes([137,80,78,71,13,10,26,10])
first=header+chunk(b'iCCP',b'Profile')+chunk(b'cICP',bytes([1,13,0,1]))
last=chunk(b'iTXt',b'Copyright'+bytes(5)+b'Artist')+chunk(b'IDAT',b'payload')+chunk(b'IEND',b'')
optional=chunk(b'tEXt',b'File'+bytes(1)+b'source')+chunk(b'zTXt',b'cycles.Key.total_time'+bytes(1)+b'time')
out=BytesIO()
_copy_png(BytesIO(first+optional+last),out)
assert out.getvalue()==first+last
for broken in (first,first+last[:-1],first+last+b'x',first+last.replace(b'payload',b'payloae')):
    try: _copy_png(BytesIO(broken),BytesIO())
    except ValueError: pass
    else: raise AssertionError('Damaged chunk accepted')
print('PROFILE OK')
"""
        result = subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "--python-expr",
                script,
                "--",
                json.dumps(PROFILE),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=Path.cwd(),
        )
        self.assertEqual(result.returncode, 0, result.stdout[-900:] + result.stderr[-900:])
        self.assertIn("PROFILE OK", result.stdout)
