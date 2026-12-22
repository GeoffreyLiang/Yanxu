def apply(rows, strength):
    result = [dict(r) for r in rows]
    for i in range(1,len(rows)-1):
        if abs(rows[i-1]['rgb'][0]-rows[i+1]['rgb'][0]) > 60:
            continue
        a,b,c = (rows[j]['z'] for j in (i-1,i,i+1))
        result[i]['z'] = round(b+strength*(a-2*b+c-0.08)*0.25,6)
    return result
