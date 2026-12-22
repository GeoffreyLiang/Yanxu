"""几何与纹理的最小对照，Python 3.10+，不需下载数据。"""
from pathlib import Path
import argparse
import json
import math

# SELECTED IMPORTS

def pipeline(points, strength, skip):
    trace = []
    # SELECTED CALLS
    return points, trace

def run(strength=1.0, skip=''):
    rows = json.loads(Path(__file__).with_name('sample.json').read_text(encoding='utf8'))
    inputs = [{k:v for k,v in r.items() if k!='truth'} for r in rows]
    result, trace = pipeline(inputs, strength, skip)
    assert len(result) == len(rows) and len(rows) > 0
    assert all(r['x']==i and len(r['rgb'])==3 and math.isfinite(r['z']) and
               all(math.isfinite(c) and 0<=c<=255 for c in r['rgb']) for i,r in enumerate(result))
    n = len(rows)
    z = sum(abs(r['z']-row['truth'][0]) for r,row in zip(result,rows))/n
    rgb = sum(abs(a-b) for r,row in zip(result,rows)
              for a,b in zip(r['rgb'],row['truth'][1]))/(3*n)
    return {'metrics':{'z_mae':round(z,7),'rgb_mae':round(rgb,7),'points':n},
            'modules':trace, 'points':result}

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--strength',type=float,default=1.0)
    p.add_argument('--skip',default='')
    p.add_argument('--seed',type=int,default=0)
    args = p.parse_args()
    print(json.dumps(run(args.strength, args.skip),sort_keys=True,allow_nan=False))
