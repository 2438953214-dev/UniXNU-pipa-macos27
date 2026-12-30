#!/usr/bin/env python3
import os, struct, subprocess, sys

REAL = os.environ.get('REAL_OBJCOPY') or os.path.join(os.path.expanduser('~'), 'tools/bin/llvm-objcopy')

def main():
    argv = sys.argv[1:]
    rm, glob, rest = [], [], []
    for a in argv:
        if a.startswith('--remove-section='):
            rm.append(a)
        elif a.startswith('--globalize-symbol='):
            glob.append(a.split('=', 1)[1])
        else:
            rest.append(a)
    r = subprocess.run([REAL] + rm + rest)
    if r.returncode != 0:
        return r.returncode
    if not glob:
        return 0
    out = rest[-1]
    data = bytearray(open(out, 'rb').read())
    if struct.unpack_from('<I', data, 0)[0] != 0xFEEDFACF:
        sys.stderr.write('macho-objcopy: not MH_MAGIC_64: %s\n' % out)
        return 1
    ncmds = struct.unpack_from('<I', data, 16)[0]
    off = 32
    symtab = None
    for _ in range(ncmds):
        cmd, size = struct.unpack_from('<II', data, off)
        if cmd == 0x2:
            symtab = struct.unpack_from('<IIII', data, off + 8)
        off += size
    if symtab is None:
        sys.stderr.write('macho-objcopy: no LC_SYMTAB\n')
        return 1
    symoff, nsyms, stroff, strsize = symtab
    want = set()
    for g in glob:
        want.add(g)
        want.add('_' + g)
        want.add('__' + g)
    changed = []
    for i in range(nsyms):
        so = symoff + i * 16
        n_strx, n_type, n_sect, n_desc, n_value = struct.unpack_from('<IBBHQ', data, so)
        if n_strx == 0 or n_strx >= strsize:
            continue
        start = stroff + n_strx
        end = data.index(b'\0', start)
        nm = data[start:end].decode('utf-8', 'replace')
        if nm in want and not (n_type & 1):
            struct.pack_into('<B', data, so + 4, (n_type | 1) & 0xFF)
            changed.append(nm)
    open(out, 'wb').write(bytes(data))
    print('macho-objcopy: globalized %d %r' % (len(changed), changed))
    return 0

sys.exit(main())
