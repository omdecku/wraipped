"""Synthetic-only optical permutations. Render the real fixture, then isolate
the role presentation for QA. Never read or edit an owner's edition or stats.
"""
from pathlib import Path
import argparse
import json
import re
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
import archetypes as crest
from examples.demo_fixture import sample_native


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    target=parser.parse_args().output
    target.mkdir()
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        sample_native(tmp/'fixture')
        html=tmp/'optics.html'
        subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),
                        str(ROOT/'examples/demo-full-story.json'),str(html),
                        '--stats',str(tmp/'fixture'/'stats.json')],check=True)
        base=html.read_text('utf8')
    data=re.search(r'<script type="application/json" id="data">(.*?)</script>',base,re.S)[1]
    fixture=json.loads(data)
    if fixture['share'].get('sample') is not True:
        raise ValueError('Synthetic optics only')
    old=fixture['share']['signal']
    slot=next(c for c in fixture['cards'] if c.get('insights')=='class')
    scene=re.search(r'<section class="slide [^>]+layout-class .*?</section>',base,re.S)[0]
    before=re.search(r'<figure class="signal-visual crest" .*?</figure>',scene,re.S)[0]
    default_title=slot['title']
    default_body=slot['body']
    # Use role requirements verbatim, not a fictional color-driven class.
    for key,req,names,copy in crest.ROLES:
        mark=crest.edition(req)
        assert mark['class_id']==key
        fixture['share']['signal']=mark
        slot.update(title=names[1],body=copy[1])
        new=scene.replace(before,crest.crest_art(req,True))
        new=new.replace('data-class="'+old['class_id']+'"','data-class="'+key+'"')
        new=new.replace('data-rarity="'+old['rarity']+'"','data-rarity="'+mark['rarity']+'"')
        new=new.replace(default_title,slot['title']).replace(default_body,slot['body'])
        result=base.replace(scene,new).replace(data,json.dumps(fixture,ensure_ascii=False).replace('<','\\u003c'))
        (target/(key+'.html')).write_text(result,encoding='utf8')
    print(len(crest.ROLES),'optical variants in',target)


if __name__=='__main__':
    main()
