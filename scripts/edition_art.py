"""Static plates and lossless WOFF packaging for the project's two OFL fonts."""
import base64
import re
import struct
import zlib
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
# Old project artwork: three local four-up sheets. The CSS picks one cell.
SHEETS = {
    'archive': ('wizard', 'files', 'phone', 'door'),
    'objects': ('monitor', 'eye', 'loop', 'trophy'),
    'terrain': ('pointer', 'paper', 'brain', 'road'),
}


def woff(ttf):
    """Wrap the bundled, compact SFNTs, retaining every original variable-font table.

    The WOFF directory is sorted by tag, data remains in original physical order.
    https://www.w3.org/TR/WOFF/ 3–4. This is not a loader for untrusted fonts.
    """
    flavor, count = struct.unpack_from('>4sH', ttf)
    tables = [struct.unpack_from('>4sIII', ttf, 12 + 16*i) for i in range(count)]
    offset = 44 + 20*count
    encoded, directory = bytearray(), []
    for tag, checksum, start, size in sorted(tables, key=lambda row: row[2]):
        raw = ttf[start:start+size]
        packed = zlib.compress(raw, 7)
        if len(packed) >= len(raw):
            packed = raw
        directory.append(struct.pack('>4sIIII', tag, offset+len(encoded), len(packed), size, checksum))
        encoded.extend(packed)
        encoded.extend(b'\0' * (-len(encoded) % 4))
    header = struct.pack('>4s4sIHHIHH5I', b'wOFF', flavor, offset+len(encoded),
                         count, 0, len(ttf), 1, 0, 0, 0, 0, 0, 0)
    return header + b''.join(sorted(directory)) + encoded


def plate_markup(picture, value=''):
    """Only our local washer or known sheet cells. Never inject supplied art."""
    if picture == 'meadow':
        graphic = '<span class="field-negative" aria-hidden="true"></span>'
    elif picture == 'cycle':
        graphic = (ASSETS/'images'/'demo-cycle.svg').read_text(encoding='utf-8')
    else:
        sheet = next(key for key, names in SHEETS.items() if picture in names)
        cell = SHEETS[sheet].index(picture)
        graphic = (f'<span class="archive-print sheet-{sheet} cell-{cell}" '
                   'aria-hidden="true"></span>')
    hidden = '' if value else ' aria-hidden="true"'
    return f'<div class="plate"{hidden}>{graphic}{value}</div>'


def bind_prints(replacements, assets):
    """Native plates only: do not embed a 2×2 sheet to show one quarter."""
    markup = replacements['__SLIDES__']
    rules=[]
    def emit(target,name):
        raw=(assets/'plates'/(name+'.avif')).read_bytes()
        if raw[4:12]!=b'ftypavif':
            raise ValueError('Missing native AVIF plate: '+name)
        uri=base64.b64encode(raw).decode('ascii')
        rules.append(f'{target}{{background-image:url("data:image/avif;base64,{uri}")}}')
    for sheet,names in SHEETS.items():
        for i,name in enumerate(names):
            if f'<span class="archive-print sheet-{sheet} cell-{i}"' in markup:
                emit(f'.sheet-{sheet}.cell-{i}',name)
    if 'class="field-negative"' in markup:
        emit('#slides .art-meadow .field-negative','meadow')
    replacements['__PRINTS__']='\n'.join(rules)
