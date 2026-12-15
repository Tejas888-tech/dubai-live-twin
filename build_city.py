"""Builds city.json for Living Dubai from OpenStreetMap (Overpass API).
Run: python build_city.py   (writes city.json next to index.html)"""
import gzip, json, math, random, re, collections, sys, os, time, urllib.request, urllib.parse
# Real (mapped) areas. The first is the original centre; each further box is drawn from map data too.
BOXES = [("centre", (25.168, 55.248, 25.218, 55.308)),
         ("garhoud-airport", (25.228, 55.325, 25.262, 55.385)),
         ("marina", (25.060, 55.122, 25.097, 55.160)),
         ("deira", (25.255, 55.293, 25.288, 55.335)),
         ("dubai-knowledge-park", (25.094, 55.154, 25.113, 55.176))]
def query(box):
    S, W, N, E = box; b = f"({S},{W},{N},{E})"
    return ("[out:json][timeout:170];(" + "".join(f + b + ";" for f in [
        'way["building"]', 'relation["building"]', 'way["building:part"]', 'way["highway"]', 'way["railway"]',
        'way["natural"~"water|coastline|tree_row|wood|scrub"]', 'relation["natural"="water"]', 'way["waterway"]',
        'way["leisure"~"park|garden|pitch|golf_course|playground|stadium"]', 'way["landuse"]', 'way["amenity"="parking"]',
        'node["natural"="tree"]', 'node["highway"="traffic_signals"]', 'node["tourism"]',
        'node["amenity"~"place_of_worship|hospital|school|university|fuel|cafe|restaurant"]', 'node["public_transport"="station"]',
        'way["aeroway"~"runway|taxiway|apron|terminal"]']) + ");out geom;")
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
HERE = os.path.dirname(os.path.abspath(__file__))
def fetch(name, box):
    local = os.environ.get("OSM_DIR")
    if local:  # offline build from saved Overpass answers: <OSM_DIR>/<name>.json
        p = os.path.join(local, name + ".json")
        if os.path.exists(p): print("using", p); return json.load(open(p))
    body = urllib.parse.urlencode({"data": query(box)}).encode()
    for attempt in range(12):  # the public servers are often busy: keep trying for up to about 20 minutes
        for url in ENDPOINTS:
            try:
                req = urllib.request.Request(url, data=body, headers={"User-Agent": "dubai-live-twin/1.0 (github)"})
                raw = urllib.request.urlopen(req, timeout=200).read()
                d = json.loads(raw)
                if d.get("elements"):
                    print(name, "fetched", len(raw), "bytes from", url); return d
                print("empty answer from", url, str(raw[:200]))
            except Exception as e:
                print("failed", url, e)
            time.sleep(5)
        time.sleep(30)
    sys.exit("no Overpass server answered for " + name)
parts_d = [fetch(n, b) for n, b in BOXES]
seen = set(); elems = []
for pd in parts_d:
    for e in pd["elements"]:
        k = (e["type"], e["id"])
        if k in seen: continue
        seen.add(k); elems.append(e)
d = {"elements": elems, "osm3s": {"timestamp_osm_base": min(pd["osm3s"]["timestamp_osm_base"] for pd in parts_d)}}
random.seed(7)
E = d['elements']
LAT0, LON0 = 25.193, 55.278
MN = 110850.0
ME = 111320.0 * math.cos(math.radians(LAT0))
def xy(p): return (round((p['lon'] - LON0) * ME, 1), round((p['lat'] - LAT0) * MN, 1))

names = []; nidx = {}
def name_of(t):
    n = t.get('name:en') or t.get('name')
    if not n: return -1
    if n not in nidx: nidx[n] = len(names); names.append(n)
    return nidx[n]

def num(v):
    if v is None: return None
    m = re.match(r'\s*([0-9]+(?:\.[0-9]+)?)', str(v).replace(',', '.'))
    return float(m.group(1)) if m else None

def area(poly):
    a = 0
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
        a += x1 * y2 - x2 * y1
    return a / 2

def inside(pt, poly):
    x, y = pt; c = False; j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
        j = i
    return c

def ring_from_way(e):
    g = [xy(p) for p in e['geometry']]
    if len(g) > 2 and g[0] == g[-1]: g = g[:-1]
    return g

def rings_from_rel(e, role='outer'):
    segs = [[xy(p) for p in m['geometry']] for m in e.get('members', []) if m.get('role') == role and m.get('geometry')]
    rings = []
    while segs:
        r = segs.pop(0)
        changed = True
        while r[0] != r[-1] and changed:
            changed = False
            for i, s in enumerate(segs):
                if s[0] == r[-1]: r += s[1:]
                elif s[-1] == r[-1]: r += s[::-1][1:]
                elif s[-1] == r[0]: r = s + r[1:]
                elif s[0] == r[0]: r = s[::-1] + r[1:]
                else: continue
                segs.pop(i); changed = True; break
        if len(r) > 3:
            if r[0] == r[-1]: r = r[:-1]
            rings.append(r)
    return rings

def simplify(poly, tol=0.4):
    out = []
    for p in poly:
        if out and abs(p[0] - out[-1][0]) < tol and abs(p[1] - out[-1][1]) < tol: continue
        out.append(p)
    return out

KIND = {'house': 1, 'villa': 1, 'detached': 1, 'residential': 2, 'apartments': 2, 'commercial': 3, 'office': 3, 'retail': 4, 'supermarket': 4, 'hotel': 5,
        'industrial': 6, 'warehouse': 6, 'service': 6, 'garages': 7, 'garage': 7, 'roof': 7, 'parking': 7, 'tent': 7, 'kiosk': 7, 'carport': 7,
        'mosque': 8, 'school': 9, 'civic': 9, 'train_station': 9, 'stadium': 9, 'construction': 10}

# ---------- buildings ----------
parts = []; outlines = []
for e in E:
    t = e.get('tags', {})
    isb = 'building' in t; isp = 'building:part' in t
    if not (isb or isp): continue
    if e['type'] == 'way' and e.get('geometry'): rings = [ring_from_way(e)]
    elif e['type'] == 'relation': rings = rings_from_rel(e)
    else: continue
    for r in rings:
        r = simplify(r)
        if len(r) < 3 or abs(area(r)) < 4: continue
        rec = {'id': e['id'], 't': t, 'r': r, 'part': isp and not isb}
        (parts if rec['part'] else outlines).append(rec)

# outline hidden when it holds parts
def cen(r): return (sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r))
pc = [cen(p['r']) for p in parts]
grid = collections.defaultdict(list)
for i, c in enumerate(pc): grid[(int(c[0] // 200), int(c[1] // 200))].append(i)
def has_part(o):
    xs = [p[0] for p in o['r']]; ys = [p[1] for p in o['r']]
    for gx in range(int(min(xs) // 200), int(max(xs) // 200) + 1):
        for gy in range(int(min(ys) // 200), int(max(ys) // 200) + 1):
            for i in grid.get((gx, gy), []):
                if inside(pc[i], o['r']): return True
    return False

OVERRIDE = {446646206: 828.0}
B = []; stats = collections.Counter()
for rec in outlines + parts:
    t = rec['t']; r = rec['r']
    if not rec['part'] and parts and has_part(rec):
        if num(t.get('height')) is None and rec['id'] not in OVERRIDE: stats['outline_skipped'] += 1; continue
        # keep only a low podium if outline is tagged; parts carry the tower
        stats['outline_kept_low'] += 1
    a = abs(area(r))
    h = num(t.get('height')); lv = num(t.get('building:levels')); src = 1
    if rec['id'] in OVERRIDE: h = OVERRIDE[rec['id']]
    if h is None and lv is not None: h = lv * 3.6 + 1.5; src = 2
    bt = t.get('building') or t.get('building:part') or 'yes'
    k = KIND.get(bt, 0)
    if h is None:
        src = 0
        if k == 7: h = 4.0
        elif k == 1: h = 8.0
        elif k == 10: h = 6.0
        elif a < 120: h = 5.0
        elif a < 450: h = 8.5 + random.random() * 2
        elif a < 1500: h = 12 + random.random() * 10
        else: h = 14 + random.random() * 18
    minh = num(t.get('min_height'))
    if minh is None and num(t.get('building:min_level')) is not None: minh = num(t.get('building:min_level')) * 3.6
    minh = minh or 0
    if h <= minh: h = minh + 3
    if k == 0:
        k = 1 if (src == 0 and a < 450) else (3 if h > 40 else 2)
    if area(r) < 0: r = r[::-1]  # counter-clockwise
    lvl = int(lv) if lv else max(1, int(round((h - minh) / 3.6)))
    flat = [c for p in r for c in p]
    B.append([rec['id'], round(h, 1), round(minh, 1), k, src, name_of(t), lvl, flat])
    stats['src%d' % src] += 1
print('buildings', len(B), stats)

# ---------- roads graph ----------
DRIVE = {'motorway': 0, 'trunk': 0, 'motorway_link': 1, 'trunk_link': 1, 'primary': 2, 'primary_link': 3, 'secondary': 3, 'secondary_link': 4,
         'tertiary': 4, 'tertiary_link': 5, 'unclassified': 5, 'residential': 5, 'living_street': 6, 'service': 6}
FOOT = {'footway', 'pedestrian', 'path', 'cycleway', 'steps'}
WIDTH = [3.6, 3.6, 3.5, 3.4, 3.3, 3.2, 3.0]
DEFL = [3, 1, 3, 1, 2, 1, 1]
ways = []
for e in E:
    t = e.get('tags', {})
    if e['type'] != 'way' or 'highway' not in t or not e.get('geometry'): continue
    hw = t['highway']
    if hw not in DRIVE: continue
    ways.append(e)
cnt = collections.Counter()
for w in ways:
    for nd in w['nodes']: cnt[nd] += 1
    cnt[w['nodes'][0]] += 1; cnt[w['nodes'][-1]] += 1
sig = set(e['id'] for e in E if e['type'] == 'node' and e.get('tags', {}).get('highway') == 'traffic_signals')
nodes = {}; NL = []
def nid(nd, p):
    if nd not in nodes: nodes[nd] = len(NL); NL.append([p[0], p[1], 1 if nd in sig else 0])
    return nodes[nd]
EDGES = []
for w in ways:
    t = w['tags']; c = DRIVE[t['highway']]
    lanes = num(t.get('lanes'))
    ow = 1 if t.get('oneway') in ('yes', '1', 'true') or t['highway'] in ('motorway', 'motorway_link') or t.get('junction') == 'roundabout' else (2 if t.get('oneway') == '-1' else 0)
    if lanes is None: lanes = DEFL[c] * (1 if ow else 2)
    lanes = int(max(1, min(8, lanes)))
    layer = num(t.get('layer')) or 0
    if t.get('layer', '').startswith('-'): layer = -num(t['layer'][1:])
    br = t.get('bridge') not in (None, 'no'); tu = t.get('tunnel') not in (None, 'no')
    L = layer if br and layer > 0 else (1 if br else (-1 if tu or layer < 0 else 0))
    g = [xy(p) for p in w['geometry']]; nd = w['nodes']
    if ow == 2: g = g[::-1]; nd = nd[::-1]; ow = 1
    start = 0
    for i in range(1, len(nd)):
        if cnt[nd[i]] > 1 or nd[i] in sig or i == len(nd) - 1:
            seg = g[start:i + 1]
            if len(seg) >= 2:
                EDGES.append({'c': c, 'l': lanes, 'o': ow, 'n': name_of(t), 'a': nid(nd[start], g[start]), 'b': nid(nd[i], g[i]), 'L': L, 'g': seg})
            start = i
# node heights
inc = collections.defaultdict(list)
for e in EDGES: inc[e['a']].append(e['L']); inc[e['b']].append(e['L'])
LH = 6.5
def nh(n):
    ls = inc[n]
    if 0 in ls: return 0.0
    pos = [l for l in ls if l > 0]
    if pos and len(pos) == len(ls): return min(pos) * LH
    if pos: return 0.0
    return -8.0
R = []
for e in EDGES:
    g = e['g']; ha = nh(e['a']); hb = nh(e['b']); mid = e['L'] * LH if e['L'] > 0 else (-8.0 if e['L'] < 0 else 0.0)
    cum = [0]
    for i in range(1, len(g)): cum.append(cum[-1] + math.hypot(g[i][0] - g[i - 1][0], g[i][1] - g[i - 1][1]))
    Lt = cum[-1] or 1; ramp = min(90, Lt / 2)
    zs = []
    for s in cum:
        if s < ramp: z = ha + (mid - ha) * (s / ramp)
        elif s > Lt - ramp: z = hb + (mid - hb) * ((Lt - s) / ramp)
        else: z = mid
        if e['L'] == 0: z = ha + (hb - ha) * s / Lt if (ha or hb) else 0
        zs.append(round(z, 1))
    flat = []
    for (x, y), z in zip(g, zs): flat += [x, y, z]
    R.append([e['c'], e['l'], e['o'], e['n'], e['a'], e['b'], flat])
print('edges', len(R), 'nodes', len(NL), 'signals', sum(n[2] for n in NL))

# footways (render only)
F = []
for e in E:
    t = e.get('tags', {})
    if e['type'] == 'way' and t.get('highway') in FOOT and e.get('geometry') and t.get('tunnel') in (None, 'no') and t.get('indoor') in (None, 'no') and t.get('layer', '0') in ('0', '', None):
        F.append([c for p in e['geometry'] for c in xy(p)])
print('footways', len(F))

# ---------- areas ----------
AK = {'grass': 1, 'greenery': 1, 'garden': 2, 'park': 2, 'village_green': 1, 'recreation_ground': 2, 'pitch': 3, 'playground': 4, 'golf_course': 2, 'scrub': 5, 'wood': 5,
      'water': 6, 'basin': 6, 'reflecting_pool': 6, 'parking': 7, 'construction': 8, 'brownfield': 9, 'residential': 10, 'commercial': 11, 'retail': 11, 'industrial': 12, 'railway': 12, 'stadium': 3}
A = []
for e in E:
    t = e.get('tags', {})
    k = None
    if t.get('natural') == 'water' or t.get('waterway') in ('riverbank', 'canal') and e['type'] != 'way': k = 6
    elif t.get('natural') == 'water': k = 6
    elif t.get('leisure') in AK: k = AK[t['leisure']]
    elif t.get('amenity') == 'parking' and t.get('parking') not in ('multi-storey', 'underground'): k = 7
    elif t.get('landuse') in AK: k = AK[t['landuse']]
    elif t.get('natural') in ('scrub', 'wood'): k = 5
    elif t.get('aeroway') == 'apron': k = 13
    if k is None: continue
    if e['type'] == 'way' and e.get('geometry'):
        g = e['geometry']
        if g[0]['lat'] != g[-1]['lat'] or g[0]['lon'] != g[-1]['lon']: continue
        rings = [ring_from_way(e)]
    elif e['type'] == 'relation': rings = rings_from_rel(e)
    else: continue
    for r in rings:
        r = simplify(r, .8)
        if len(r) < 3: continue
        if area(r) < 0: r = r[::-1]
        A.append([k, round(abs(area(r))), [c for p in r for c in p]])
# runways and taxiways: buffer the centre line into a paved strip
for e in E:
    t = e.get('tags', {})
    if e['type'] != 'way' or t.get('aeroway') not in ('runway', 'taxiway') or not e.get('geometry'): continue
    g = [xy(p) for p in e['geometry']]; hw = (num(t.get('width')) or (60 if t['aeroway'] == 'runway' else 23)) / 2
    for i in range(1, len(g)):
        (x1, y1), (x2, y2) = g[i - 1], g[i]; L = math.hypot(x2 - x1, y2 - y1)
        if L < 1: continue
        nx, ny = -(y2 - y1) / L * hw, (x2 - x1) / L * hw
        r = [(x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x2 - nx, y2 - ny), (x2 + nx, y2 + ny)]
        if area(r) < 0: r = r[::-1]
        A.append([14 if t['aeroway'] == 'runway' else 13, round(abs(area(r))), [round(c, 1) for p in r for c in p]])
A.sort(key=lambda a: (a[0] in (10, 11, 12) and -1 or 0, -a[1]))
print('areas', len(A), collections.Counter(a[0] for a in A))

# ---------- trees ----------
T = []
for e in E:
    t = e.get('tags', {})
    if e['type'] == 'node' and t.get('natural') == 'tree': T.append(list(xy(e)) + [1])
    if e['type'] == 'way' and t.get('natural') == 'tree_row' and e.get('geometry'):
        g = [xy(p) for p in e['geometry']]
        for i in range(1, len(g)):
            l = math.hypot(g[i][0] - g[i - 1][0], g[i][1] - g[i - 1][1]); n = max(1, int(l / 9))
            for j in range(n): T.append([round(g[i - 1][0] + (g[i][0] - g[i - 1][0]) * j / n, 1), round(g[i - 1][1] + (g[i][1] - g[i - 1][1]) * j / n, 1), 1])
real_trees = len(T)
# fill gardens and parks (estimated vegetation)
for a in A:
    if a[0] not in (1, 2, 5): continue
    r = list(zip(a[2][0::2], a[2][1::2])); n = int(a[1] / (260 if a[0] == 2 else 700))
    xs = [p[0] for p in r]; ys = [p[1] for p in r]
    for _ in range(min(n, 400)):
        p = (random.uniform(min(xs), max(xs)), random.uniform(min(ys), max(ys)))
        if inside(p, r): T.append([round(p[0], 1), round(p[1], 1), 0])
print('trees', len(T), 'real', real_trees)

# ---------- POIs ----------
PK = {'hotel': 'hotel', 'attraction': 'sight', 'museum': 'sight', 'gallery': 'sight', 'viewpoint': 'view', 'aquarium': 'sight', 'theme_park': 'sight', 'zoo': 'sight', 'artwork': 'art',
      'cafe': 'cafe', 'restaurant': 'food', 'place_of_worship': 'mosque', 'hospital': 'health', 'school': 'school', 'university': 'school', 'fuel': 'fuel', 'ferry_terminal': 'ferry'}
P = []
for e in E:
    t = e.get('tags', {})
    if e['type'] != 'node': continue
    k = PK.get(t.get('tourism')) or PK.get(t.get('amenity'))
    if t.get('railway') == 'station': k = 'metro'
    if not k: continue
    n = t.get('name:en') or t.get('name')
    if k in ('cafe', 'food', 'art') and not n: continue
    P.append([k, name_of(t), *xy(e)])
print('pois', len(P), collections.Counter(p[0] for p in P))

# ---------- rail ----------
RL = []
for e in E:
    t = e.get('tags', {})
    if e['type'] == 'way' and t.get('railway') in ('subway', 'light_rail', 'tram', 'rail') and e.get('geometry'):
        z = 12.0 if t.get('bridge') else (0.3 if t.get('railway') == 'tram' else -10.0)
        RL.append([t['railway'], name_of(t), [c for p in e['geometry'] for c in (*xy(p), z)]])
print('rail', len(RL))

out = {'o': [LAT0, LON0, MN, ME], 'names': names, 'b': B, 'r': R, 'n': NL, 'f': F, 'a': A, 't': T, 'p': P, 'rl': RL,
       'meta': {'osm_base': d['osm3s']['timestamp_osm_base'], 'bbox': list(BOXES[0][1]), 'boxes': [[n] + list(b) for n, b in BOXES]}}
s = json.dumps(out, separators=(',', ':'))
open(os.path.join(os.environ.get('OUT_DIR', HERE), 'city.json'), 'w').write(s)
print('json bytes', len(s))
