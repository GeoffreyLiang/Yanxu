"""确定性 CPU 验收样本。真值仅用于评价，处理过程只看带噪点和颜色。"""
import json
from pathlib import Path

def points():
    rows=[]
    for i in range(15):
        z = 0.04*(i-7)**2 + (0.8 if i>=9 else 0)
        color = [35+i*3,90+i*3,120+i] if i<9 else [170+i,135+i,80-i]
        rows.append({'x':i, 'y': i%3/10,
                     'z':round(z + (0.08 if i%2 else -0.09) + (0.55 if i==5 else 0),4),
                     'rgb':[c + (5 if (i+j)%2==0 else -7) for j,c in enumerate(color)],
                     'truth':[round(z,4),color]})
    return rows
if __name__ == '__main__':
    Path('sample.json').write_text(json.dumps(points(),indent=2)+'\n',encoding='utf8')
