def apply(rows, strength):
    result = [dict(r) for r in rows]
    for i in range(1,len(rows)-1):
        if abs(rows[i-1]['rgb'][0]-rows[i+1]['rgb'][0]) < 60:
            result[i]['rgb'] = [round(b+strength*(a-2*b+c)*0.25,6) for a,b,c in
                                zip(rows[i-1]['rgb'],rows[i]['rgb'],rows[i+1]['rgb'])]
    return result
