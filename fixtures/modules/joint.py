def apply(rows, strength):
    result = [dict(r) for r in rows]
    for i in range(1,len(rows)):
        gap = abs(rows[i]['z']-rows[i-1]['z'])
        w = strength * 0.15/(1+gap*gap*25)
        result[i]['rgb'] = [round(b+w*(a-b),6) for a,b in zip(rows[i-1]['rgb'],rows[i]['rgb'])]
    return result
