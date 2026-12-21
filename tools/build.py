import pyarrow.parquet as pq, json, re
from shapely import wkb
from shapely.geometry import Point
H=re.compile('[가-힣]')
AR=re.compile(r'([가-힣0-9]*[가-힣](동|읍|면|리|로|길))\s*(\d+(?:-\d+)?)')
L=lambda t:pq.read_table(f'/tmp/ov/{t}.parquet').to_pylist()
def nm(r):
    n=r['names'] or {}
    c=(n.get('common') or {})
    if isinstance(c,list): c=dict(c)
    return c.get('ko') or n.get('primary') or ''
feats=[]
def add(cat,kind,name,g):
    if g.geom_type!='Point': g=g.simplify(0.0003)
    rings=[];typ='.'
    for x in getattr(g,'geoms',[g]):
        if x.geom_type=='Polygon': rings.append(list(x.exterior.coords));typ='P'
        elif x.geom_type in('LineString','LinearRing'): rings.append(list(x.coords));typ='L'
        elif x.geom_type=='Point': rings.append([x.coords[0]])
    rings=[r for r in rings if r]
    if not rings: return
    k=5 if typ=='.' else 4
    feats.append([cat,kind,name,[[c for lo,la in r for c in (round(la,k),round(lo,k))] for r in rings],typ])
WK={'reservoir':'저수지','pond':'연못','river':'하천','stream':'개울','lake':'호수','canal':'수로','drain':'수로','ditch':'수로','spring':'샘','waterfall':'폭포','water':'물가'}
for r in L('water'):
    c,s,n=r['class'],r['subtype'],nm(r)
    if c in('wastewater','swimming_pool','sea','water_hazard'):continue
    if c in('stream','drain','ditch','canal') and not n: continue
    add('water',WK.get(c,'물가'),n,wkb.loads(r['geometry']))
for r in L('land'):
    c,n=r['class'],nm(r)
    if c=='peak' and n and H.search(n) and n!='삼각점': add('mountain','산봉우리'+(f" {int(r['elevation'])}m" if r.get('elevation') else ''),n,wkb.loads(r['geometry']))
    elif r['subtype']=='forest': add('forest','숲',n if n and H.search(n) else '',wkb.loads(r['geometry']))
    elif c=='sand': add('water','모래밭',n,wkb.loads(r['geometry']))
    elif c=='wetland': add('water','습지',n,wkb.loads(r['geometry']))
for r in L('land_use'):
    s,c,n=r['subtype'],r['class'],nm(r)
    g=lambda:wkb.loads(r['geometry'])
    if s=='park' and n!='주차장': add('park','공원',n,g())
    elif c=='garden' and n: add('park','정원',n,g())
    elif c=='meadow': add('park','초원',n,g())
    elif c in('cemetery','grave_yard'): add('grave','묘지',n,g())
    elif c=='university': add('campus','대학교',n,g())
    elif c=='stadium' or (c=='pitch' and n): add('sports','경기장' if c=='stadium' else '운동장',n,g())
    elif c=='nature_reserve': add('forest','자연보호구역',n,g())
PC={'park':('park','공원'),'dog_park':('park','공원'),'garden':('park','정원'),'nature_reserve':('forest','자연보호구역'),'forest':('forest','숲'),'mountain':('mountain','산'),'lake':('water','호수'),'river':('water','하천'),'waterfall':('water','폭포'),'train_station':('urban','역'),'shopping_mall':('urban','쇼핑몰'),'college_university':('campus','대학교'),'stadium_arena':('sports','경기장'),'cemetery':('grave','묘지'),'amusement_park':('urban','놀이공원')}
addrs=[]
for r in L('place'):
    n=r['names']['primary'] if r['names'] else ''
    p=wkb.loads(r['geometry'])
    a=r['addresses'] and r['addresses'][0]
    if a and a.get('freeform') and a.get('country')=='KR':
        m=AR.search(a['freeform'])
        g=re.sub('^(경상북도|경북)?(구미시|김천시|칠곡군|상주시|군위군|성주군|의성군)?','',m.group(1)) if m else ''
        if m and len(g)>1: addrs+= [round(p.y,5),round(p.x,5),g+' '+m.group(3)]
    bc=r['basic_category']
    if bc in PC and n and H.search(n) and not n.startswith('주차'): add(*PC[bc],n,p)
cty=[]
for r in L('division_area'):
    if r['subtype']=='county':
        g=wkb.loads(r['geometry']).simplify(0.002)
        polys=getattr(g,'geoms',[g])
        cty.append([nm(r),[[c for lo,la in pg.exterior.coords for c in (round(la,4),round(lo,4))] for pg in polys]])
spots=[]
def sp(g,name,kind):
    p=g if g.geom_type=='Point' else g.representative_point()
    spots.append([round(p.y,5),round(p.x,5),name or '',kind])
SPC={'christian_place_of_worship':'교회','buddhist_place_of_worship':'사찰','place_of_worship':'종교시설','historic_site':'유적·기념물','monument':'기념비','museum':'박물관','library':'도서관','art_gallery':'미술관','cultural_center':'문화센터','campground':'야영장','recreational_trail_or_path':'산책로','playground':'놀이터','community_center':'마을회관','arts_and_entertainment':'문화시설','amusement_park':'놀이공원','science_attraction':'과학관','park':'공원 표지'}
for r in L('place'):
    n=r['names']['primary'] if r['names'] else ''
    if r['basic_category'] in SPC and n and H.search(n): sp(wkb.loads(r['geometry']),n,SPC[r['basic_category']])
IC={'information':'안내판','viewpoint':'전망대','fountain':'분수','artwork':'조형물','bell_tower':'종탑','camp_site':'야영장','shelter':'쉼터'}
for r in L('infrastructure'):
    if r['class'] in IC: sp(wkb.loads(r['geometry']),nm(r),IC[r['class']])
for r in L('land_use'):
    c=r['class']
    if c=='religious' and nm(r): sp(wkb.loads(r['geometry']),nm(r),'사찰·교회')
    elif c=='playground': sp(wkb.loads(r['geometry']),nm(r),'놀이터')
    elif c=='plaza': sp(wkb.loads(r['geometry']),nm(r),'광장')
for r in L('land'):
    if r['class']=='peak' and nm(r) and H.search(nm(r)) and nm(r)!='삼각점': sp(wkb.loads(r['geometry']),nm(r),'산 정상')
out={'s':spots,'bbox':[35.93,128.05,36.50,128.65],'src':'Overture Maps 2026-12-16 (OpenStreetMap 기반)','f':feats,'a':addrs,'c':cty}
s=json.dumps(out,ensure_ascii=False,separators=(',',':'))
open('/home/user/pokemon-habitat/gumi.json','w').write(s)
import collections;print(len(spots),len(s),len(feats),len(addrs)//3,collections.Counter(f[0] for f in feats))
