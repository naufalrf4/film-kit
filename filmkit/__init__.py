# MIT License
#
# Copyright (c) 2026 Naufal RF
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""One stable public import namespace for the kit, portable projects and lean workers.

Keep the public commands (e.g. python -m filmkit.lips) independent of source grouping.
The groups contain modules, not duplicate packages or copies of implementations.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_private = _here.parent / ".filmkit"
_engine = _here
if (_private / "engine").is_dir():
    _engine = _private / "engine"
    __path__.append(str(_engine))
    sys.path.insert(0, str(_private))
for _group in (
    "project",
    "pipeline",
    "story",
    "audio",
    "assets",
    "gis",
    "rendering",
    "compositing",
    "delivery",
    "qa",
    "cli",
):
    _folder = _engine / _group
    if _folder.is_dir():
        __path__.append(str(_folder))
