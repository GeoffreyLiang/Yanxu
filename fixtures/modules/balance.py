def apply(rows, strength):
    return [dict(r, rgb=[round(max(0,min(255,c+strength)),6) for c in r['rgb']]) for r in rows]
