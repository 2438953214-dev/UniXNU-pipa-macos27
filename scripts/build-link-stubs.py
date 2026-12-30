#!/usr/bin/env python3
"""Archive the no-op probe hooks of kits/pipa/LinkStubs.c for the kernel link (CONFIG_XNU_EXTRA_LD_ARCHIVES)."""
import json
from pathlib import Path
from xnu_obj_config import xnu_recipe_path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'kits/pipa/LinkStubs.c'
out = ROOT / 'build/link-stubs'
out.mkdir(parents=True, exist_ok=True)
obj, archive = out / 'LinkStubs.o', out / 'libLinkStubs.a'
c_recipe = xnu_recipe_path(ROOT, 'bsd', 'bsd_init.o.json')
if c_recipe.is_file():
    rec = json.loads(c_recipe.read_text().strip().rstrip(','))
    cmd, a, j = [], rec['arguments'], 0
    while j < len(a):
        v = a[j]
        if v == rec['file']:
            cmd.append(str(source))
        elif v in ('-o', '-MF', '-MT', '-MJ'):
            if v == '-o':
                cmd.extend(['-o', str(obj)])
            j += 1
        elif v == '-Xclang' and j + 1 < len(a) and a[j + 1].startswith('-W'):
            j += 1
        elif not v.startswith('-W') and v not in ('-MD', '-MP'):
            cmd.append(v)
        j += 1
    cmd.extend(['-Wall', '-Werror'])
    subprocess.run(cmd, cwd=rec['directory'], check=True)
else:
    subprocess.run(['xcrun', '--sdk', 'iphoneos', 'clang', '-arch', 'arm64', '-mkernel', '-miphoneos-version-min=17.0',
                    '-Os', '-Wall', '-Werror', '-c', source, '-o', obj], check=True)
archive.unlink(missing_ok=True)
subprocess.run(['xcrun', 'ar', 'rcs', archive, obj], check=True)
print(archive)


# First-pass fill: weak definitions for symbols only the full-input display stack provides.
_extra = ROOT / 'kits/pipa/StubFill.c'
if _extra.is_file():
    _eo = out / 'StubFill.o'
    if c_recipe.is_file():
        _r = json.loads(c_recipe.read_text().strip().rstrip(','))
        _c, _k = [], 0
        _a = _r['arguments']
        while _k < len(_a):
            _v = _a[_k]
            if _v == _r['file']:
                _c.append(str(_extra))
            elif _v in ('-o', '-MF', '-MT', '-MJ'):
                if _v == '-o':
                    _c.extend(['-o', str(_eo)])
                _k += 1
            elif _v == '-Xclang' and _k + 1 < len(_a) and _a[_k + 1].startswith('-W'):
                _k += 1
            elif not _v.startswith('-W') and _v not in ('-MD', '-MP'):
                _c.append(_v)
            _k += 1
        _c.extend(['-Wall', '-Wno-unused-parameter'])
        subprocess.run(_c, cwd=_r['directory'], check=True)
    else:
        subprocess.run(['xcrun', '--sdk', 'iphoneos', 'clang', '-arch', 'arm64', '-mkernel',
                        '-miphoneos-version-min=17.0', '-Os', '-Wall', '-c', str(_extra), '-o', str(_eo)],
                       check=True)
    subprocess.run(['xcrun', 'ar', 'rcs', archive, _eo], check=True)
    print('stub fill archived', _eo)
