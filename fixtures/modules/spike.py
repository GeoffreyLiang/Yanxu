def apply(rows, strength):
    result = [dict(r) for r in rows]
    for i in range(1,len(rows)-1):
        a,b,c = (rows[j]['z'] for j in (i-1,i,i+1))
        if b - max(a,c)>0.3:
            result[i]['z'] = round(b+strength*((a+c)/2-b),6)
    return result
