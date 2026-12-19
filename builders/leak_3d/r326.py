from pathlib import Path
h0=__import__('sys').argv[1]
a0={'0':'../split32','14':'h14','28':'h28','20':'../nominal32'}[h0]
s0=Path('extend.py').read_text(encoding='utf-8-sig').replace("Path('Comp/h'+h)","Path('%s')"%a0).replace("Extended/h","R326/h").replace('REST,10,1','REST,3,2').replace('TIME,9','TIME,1').replace('TIME,10','TIME,2').replace('11+j','4+j').replace('10890.44','10200').replace('11343.43,11796.43,12246.0,12696.,13146.,13595.,14044.','10890.44,11343.43,11796.43,12246,12696,13146,13595,14044')
exec(s0)

