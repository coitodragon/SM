"""Extract stability / strength data of CLEAN PLANET from ShipManager-88 INITDATA
and add it to app-data/ships.js as SHIPS_DATA[cp_sm].stab.

Usage: python3 tools/build_stab.py <path to SM/INITDATA> app-data/ships.js
Offsets are documented in the project handover (Handover-LNG-Loadicator.md)."""
import json, struct, sys, os

SRC, OUT = sys.argv[1], sys.argv[2]
rd = lambda f: open(os.path.join(SRC, f), 'rb').read()
R = lambda x, d: round(x, d) if d else int(round(x))

v = rd('vessel.tms'); t = rd('tank.tms'); h = rd('hydro.tms'); b = rd('intpbnjn.tms')
MID = 137.5

# names
names = []; o = 59477
for i in range(48):
    names.append(v[o + 1:o + 1 + v[o]].decode('latin1')); o += 31
ts = struct.unpack_from('<336d', v, 60965)
AE, FE, IMAX, CAP = ts[0:48], ts[48:96], ts[96:144], ts[144:192]
FSM = {}  # SM default: all 'Actual'; per-condition modes come from the .LDP (@828)

rows = [struct.unpack_from('<11d', t, i * 88) for i in range(len(t) // 88)]
bd = [0] + [i for i in range(1, len(rows)) if rows[i][3] < rows[i - 1][3]] + [len(rows)]
tanks = []
for k in range(48):
    rr = rows[bd[k]:bd[k + 1]]
    tanks.append(dict(n=names[k], ae=R(AE[k], 3), fe=R(FE[k], 3), imax=R(IMAX[k], 1), cap=R(CAP[k], 3),
                      fsm=FSM.get(k, 'A'),
                      v=[R(r[4], 3) for r in rr], s=[R(r[3], 3) for r in rr], l=[R(r[5] - MID, 3) for r in rr],
                      t=[R(r[6], 3) for r in rr], k=[R(r[7], 3) for r in rr], i=[R(r[8], 1) for r in rr]))

hr = [struct.unpack_from('<9d', h, i * 72) for i in range(len(h) // 72)]
HB = [hr[i * 287:(i + 1) * 287] for i in range(8)]
hydro = dict(trims=[-6, -5, -4, -3, -2, -1, 0, 1], d=[R(r[0], 3) for r in HB[0]],
             D=[[R(r[1], 1) for r in blk] for blk in HB], tpc=[[R(r[2], 3) for r in blk] for blk in HB],
             mtc=[[R(r[3], 2) for r in blk] for blk in HB], lcb=[[R(r[4] - MID, 3) for r in blk] for blk in HB],
             lcf=[[R(r[5] - MID, 3) for r in blk] for blk in HB], kmt=[[R(r[6], 3) for r in blk] for blk in HB],
             kb=[[R(r[8], 3) for r in blk] for blk in HB])

kv = struct.unpack_from('<5942d', v, 1645)
flood = [kv[1 + i * 9:1 + i * 9 + 9] for i in range(55)]
s0 = 1 + 55 * 9
kn = [[kv[s0 + (blk * 55 + i) * 11:s0 + (blk * 55 + i) * 11 + 9] for i in range(55)] for blk in range(9)]
KN = dict(trims=[-6, -5, -4, -3, -2, -1, 0, 1, 2], ang=[0.1, 5, 10, 20, 30, 40, 50, 60],
          disp=[[R(r[0], 0) for r in blk] for blk in kn], v=[[[R(x, 3) for x in r[1:9]] for r in blk] for blk in kn])
FLOOD = dict(trims=[-6, -5, -4, -3, -2, -1, 0, 1], disp=[R(r[0], 0) for r in flood], v=[[R(x, 2) for x in r[1:9]] for r in flood])

wa = struct.unpack_from('<1761d', v, 63849)
WEATHER = dict(trims=[-6, -5, -4, -3, -2, -1, 0, 1], d=[R(wa[i * 4], 3) for i in range(55)],
               area=[[R(wa[(b * 55 + i) * 4 + 1], 1) for i in range(55)] for b in range(8)],
               arm=[[R(wa[(b * 55 + i) * 4 + 2], 3) for i in range(55)] for b in range(8)],
               lwl=[[R(wa[(b * 55 + i) * 4 + 3], 3) for i in range(55)] for b in range(8)], ak=65.85, breadth=45.6)
fr = struct.unpack_from('<966d', v, 51749)
frames = dict(x=[R(x, 3) for x in fr[0:322]], no=[R(x, 3) for x in fr[322:644]])
light = struct.unpack_from('<5d', v, 77961)
cum = [0.0] + list(struct.unpack_from('<321d', v, 49181))
LIGHT = dict(w=R(light[2], 2), lcg=R(light[3] - MID, 3), vcg=R(light[4], 3), cum=[R(x, 2) for x in cum])

ba = struct.unpack_from('<%dd' % (len(b) // 8), b, 0)
BJ = dict(h=[R(ba[i * 323], 2) for i in range(53)], a=[[R(x, 2) for x in ba[i * 323 + 1:(i + 1) * 323]] for i in range(53)])

BHD = [18, 50, 70, 71, 85, 86, 100, 101, 115, 116, 126, 127, 135, 149, 157]
al = struct.unpack_from('<60d', v, 648); bm = struct.unpack_from('<60d', v, 1128)
ALLOW = dict(fr=BHD, sf=[list(al[i * 4:i * 4 + 4]) for i in range(15)], bm=[list(bm[i * 4:i * 4 + 4]) for i in range(15)],
             show=[18, 50, 70, 71, 85, 86, 100, 115, 116, 126, 127, 135, 149, 157])

# constants (AE/FE/LCG/VCG from the SM condition file layout; weights Departure / Half / Arrival)
CONSTS = [
    dict(n='CREW & THEIR EFFECTS', ae=33.6, fe=56.0, lcg=R(43.561 - MID, 3), vcg=34.28, w=[5.28, 5.28, 5.28]),
    dict(n='PROVISIONS', ae=14.4, fe=56.0, lcg=R(37.6 - MID, 3), vcg=30.4, w=[6.84, 3.42, 0.68]),
    dict(n='STORES', ae=0.0, fe=170.0, lcg=R(87.421 - MID, 3), vcg=22.554, w=[75.64, 75.64, 75.64]),
    dict(n='OIL & WATER IN E/RM', ae=-4.0, fe=56.0, lcg=R(26.797 - MID, 3), vcg=20.881, w=[38.41, 38.41, 38.41]),
    dict(n='OIL & WATER IN HULL PART', ae=-5.0, fe=284.0, lcg=R(134.151 - MID, 3), vcg=3.766, w=[127.2, 127.2, 127.2]),
    dict(n='SPARE ANCHOR', ae=230.0, fe=248.0, lcg=R(238.34 - MID, 3), vcg=26.3, w=[15.13, 15.13, 15.13]),
    dict(n='ICE ACCRETION', ae=-5.0, fe=284.0, lcg=R(131.32 - MID, 3), vcg=30.5, w=[0, 0, 0]),
    dict(n='UNKNOWN', ae=-5.0, fe=284.0, lcg=0.0, vcg=0.0, w=[0, 0, 0]),
]
stab = dict(src='ShipManager-88 INITDATA (tank, vessel, hydro, intpbnjn)', mid=MID, lbp=275.0,
            tanks=tanks, hydro=hydro, weather=WEATHER, kn=KN, flood=FLOOD, frames=frames, light=LIGHT, bj=BJ, allow=ALLOW, consts=CONSTS)

js = open(OUT, encoding='utf-8').read()
pre = 'window.SHIPS_DATA='
assert js.startswith(pre)
body = js[len(pre):].rstrip().rstrip(';')
data = json.loads(body)
for s in data:
    if s['id'] == 'cp_sm':
        s['stab'] = stab
open(OUT, 'w', encoding='utf-8').write(pre + json.dumps(data, ensure_ascii=True, separators=(',', ':')) + ';\n')
print('ok', os.path.getsize(OUT))
