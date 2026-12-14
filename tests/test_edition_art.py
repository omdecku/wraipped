"""Verify the bundled local artwork and the lossless SFNT -> WOFF boundary."""
import struct
import sys
import unittest
import zlib
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from edition_art import ASSETS, SHEETS, woff, plate_markup, bind_prints


class BundledArt(unittest.TestCase):
    def test_every_font_table_round_trips_even_if_compressed_length_is_equal(self):
        for font in ('unbounded','golostext'):
            raw=(ASSETS/'fonts'/(font+'.ttf')).read_bytes()
            packed=woff(raw)
            flavor,n=struct.unpack_from('>4sH',raw)
            self.assertEqual(struct.unpack_from('>4s4sIHHI',packed),
                             (b'wOFF',flavor,len(packed),n,0,len(raw)))
            restored=bytearray(len(raw))
            restored[:12+16*n]=raw[:12+16*n]
            for i in range(n):
                tag,check,offset,size=struct.unpack_from('>4sIII',raw,12+16*i)
                name,pos,csize,actual,checksum=struct.unpack_from('>4sIIII',packed,44+20*i)
                self.assertEqual((name,checksum,actual,pos%4),(tag,check,size,0))
                buf=packed[pos:pos+csize]
                restored[offset:offset+size]=zlib.decompress(buf) if csize<size else buf
            self.assertEqual(bytes(restored),raw)

    def test_twelve_subjects_one_native_uri_per_used_panel(self):
        seen=set()
        for sheet,names in SHEETS.items():
            plates=[]
            for n,name in enumerate(names):
                plate=plate_markup(name)
                self.assertIn(f'sheet-{sheet} cell-{n}',plate)
                seen.add(plate)
                plates.append(plate)
            data={'__SLIDES__':''.join(plates*2)}
            bind_prints(data,ASSETS)
            self.assertEqual(data['__PRINTS__'].count('data:image/avif;base64,'),4)
            self.assertIn('.sheet-'+sheet+'.cell-0{',data['__PRINTS__'])
            one={'__SLIDES__':plates[2]*2}
            bind_prints(one,ASSETS)
            self.assertEqual(one['__PRINTS__'].count('data:image/avif;base64,'),1)
            self.assertIn('.sheet-'+sheet+'.cell-2{',one['__PRINTS__'])
            for subject in names:
                item=(ASSETS/'plates'/(subject+'.avif')).read_bytes()
                self.assertIn(b'ispe'+struct.pack('>III',0,623,623),item)
        self.assertEqual(len(seen),12)
        data={'__SLIDES__':plate_markup('cycle')}
        bind_prints(data,ASSETS)
        self.assertEqual(data['__PRINTS__'],'')

    def test_meadow_full_resolution_once_never_thumbnail(self):
        item=(ASSETS/'plates/meadow.avif').read_bytes()
        self.assertIn(b'ispe'+struct.pack('>III',0,1672,941),item)
        d={'__SLIDES__':plate_markup('meadow')*2}
        bind_prints(d,ASSETS)
        self.assertEqual(d['__PRINTS__'].count('data:image/avif;base64,'),1)
        self.assertIn('field-negative',d['__PRINTS__'])
