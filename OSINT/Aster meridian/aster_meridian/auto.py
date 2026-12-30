import sys,re,os,hashlib;sys.path.insert(0,'.')
from lib import *
from dec import *
def j0(P):return P[0]['json']
def tail48(b):return b[256:304].decode()
S={
'Interference Spectrum':None,
'Signed Road Register':lambda P:road(j0(P))[0],
'Prism Matrix':lambda P:(lambda s,bad:s+'|'+','.join(bad))(*prism(P)),
'Weighted Syntax':lambda P:cyk(j0(P)),
'Adjacent Powers':lambda P:adjpow(j0(P)),
'Calibration Film':lambda P:tail48(film(P)),
'Mosaic of Salt: Damaged Tesserae':lambda P:mosaic(P),
'Polyform Foundry':lambda P:foundry(j0(P)),
'Rotated Bit Bus':lambda P:bitbus(j0(P)),
'Drift Register':lambda P:drift(j0(P)),
'Overlapping Export':lambda P:export(j0(P)),
'Fragmented Seating':lambda P:seating(j0(P)),
'Drifted Public Clocks':lambda P:quadclocks(j0(P)),
'Interaction Ghost':lambda P:interaction(j0(P)),
'Single-Pass Itinerary':lambda P:itinerary(j0(P)),
'Circular Bloom: Repeated Islands':lambda P:bloom(P[1]['json'],P[0]['json'])[0],
'Factory Interlock':lambda P:jobshop(j0(P)),
'Congruence Matrix':lambda P:congruence(j0(P)),
'Network Projection':lambda P:network(j0(P)),
'Matching Vault':lambda P:vault(P[0]['json'],P[1]['json']),
'Column Cipher':lambda P:colcipher(j0(P))[:j0(P)['length']],
'Sequence Alignment':lambda P:align(j0(P)),
'Coupled Placement':lambda P:qap(j0(P)),
'Projective Alphabet':lambda P:mobius(j0(P)),
'Stripe Morgue':lambda P:stripe(P),
'Serpentine Film':lambda P:serp(j0(P)),
'Last Logbook: Anonymous Media':lambda P:logbook(P),
'Unwritten Parities':lambda P:parities(j0(P)),
'Threefold Budget':lambda P:knap3(j0(P)),
'Split Codeword':lambda P:splitcode(j0(P)),
'Subset Transcript':lambda P:subsetsum(j0(P)),
'Scarred Inscription':lambda P:inscriptions(j0(P)),
'Sealed Cargo':lambda P:cargo(j0(P)),
'Circular Multiplication':lambda P:circconv(j0(P)),
'Archive of Echoes: Broken Directory':lambda P:echoes(P),
'Trajectory Forge':lambda P:trajectory(j0(P)),
'Copper Ledger: Split Settlement':lambda P:ledger(P),
'Numbered Shares':lambda P:shares(j0(P)),
'Residue Mirror':lambda P:residue_mirror(j0(P)),
'Erased Stripes':lambda P:tail48(erased(P)),
'Projection Calc':lambda P:projection(j0(P)),
'Differential Stream':lambda P:tail48(diffstream(P)),
'Transposed Bitplanes':lambda P:tail48(bitplanes(P)),
'Latent Channel':lambda P:viterbi(j0(P)),
'Meridian Ash: Broken Datum':lambda P:datum2d(P),
'Mutual Preference':lambda P:stable(j0(P)),
'Perspective Survey':lambda P:homography(j0(P)),
'Phase Mesh':lambda P:phasemesh(j0(P)),
'Root Register':lambda P:roots_mod(j0(P)),
'Twofold Inventory':lambda P:inventory(j0(P)),
'Cipher Cages':lambda P:cages(j0(P)),
'Anonymous Scans':lambda P:scans(j0(P)),
'Cold Constellation: Twin Plates':lambda P:constellation(P),
'Lane Permutation':lambda P:tail48(lanes(P)),
'Mixed Radix':lambda P:mixedradix(j0(P)),
'Reordered Alphabet':lambda P:tail48(reorder32(P)),
'Reservoir Relay':lambda P:mincostflow(j0(P)),
'Affine Transport':lambda P:tail48(affine_transport(P)),
'Ghost Instrument: Coupled Sensors':lambda P:ghost(P),
'Hidden Dendrite':lambda P:dendrite(j0(P)),
'Balanced Severance':lambda P:severance(j0(P)),
'Composite Register':lambda P:affine_mod_robust(j0(P)),
'Red Dispatch: Shared Rig':lambda P:rig_dispatch(j0(P)),
'Ivory Mosaic: Missing Runs':lambda P:nonogram_missing(j0(P)),
'Causal Order':lambda P:causal(j0(P)),
'Unglossed Register':lambda P:unglossed(P),
'Fracture Plane':lambda P:triangulate(j0(P)),
'Blackout Timetable':lambda P:blackout(P),
'Relative Datum':lambda P:reldatum(P),
'Violet Transit: Curfew Network':lambda P:route(j0(P),lambda e,t:(t-e[9])%e[8]<e[10]),
}
k=int(sys.argv[1]);end=int(sys.argv[2]) if len(sys.argv)>2 else 61
while k<=end:
    if not os.path.exists(f'r{k}.html'):
        prev=open(f'ans{k-1}.txt',encoding='utf8').read().rstrip('\n')
        try:h=dec(k,prev)
        except Exception as e:print('DECRYPT FAIL',k,e);break
        open(f'r{k}.html','w',encoding='utf8').write(h)
    h,J=load(k);titles=re.findall(r'<h2>(.*?)</h2>',h)
    print('== record',k,titles,flush=True)
    if not all(S.get(t) for t in titles):print('NEW TYPE',[t for t in titles if not S.get(t)]);break
    ans=[]
    for t,P in zip(titles,J):
        a=S[t](P);ans.append(a);print('  ',t,'->',str(a)[:120],flush=True)
    open(f'ans{k}.txt','w',encoding='utf8').write('\n'.join(ans))
    try:dec(k+1,'\n'.join(ans)) if k<61 else None
    except Exception as e:print('ANSWER WRONG for',k);break
    k+=1
