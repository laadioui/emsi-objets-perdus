"""Genere les fixtures MongoDB et Neo4j depuis une source deterministe unique."""
from __future__ import annotations
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import bcrypt

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'scripts'/'data'; OUT.mkdir(exist_ok=True)
demo_password=os.environ.get('DEMO_PASSWORD')
if not demo_password or len(demo_password)<10:
    raise SystemExit('Definir DEMO_PASSWORD (10 caracteres minimum) dans .env avant de generer les comptes demo.')
DEMO_SALT=b'$2b$12$Wt8i37ehYbzfxDlrITzZJe'
DEMO_HASH=bcrypt.hashpw(demo_password.encode(),DEMO_SALT).decode()
CATS=['cles','electronique','sac','carte','vetement','accessoire']
COLORS=['noir','bleu','rouge','gris']; BRANDS=['Samsung','Apple','Casio','Inconnue']
TITLES=['Trousseau de cles','Telephone noir','Sac a dos bleu','Carte etudiante','Calculatrice scientifique','Parapluie rouge']
TEXTS=['avec deux cles et un porte-cle','telephone avec coque mate','sac avec cahier a l interieur','carte universitaire','calculatrice graphique','parapluie pliant']
PLACES=['Hall A','Amphi 1','Laboratoire','Cafeteria','Jardin','Accueil','Salle 12','Parking']
SITES=['Faculte des sciences','Bibliotheque centrale','Residence universitaire']
def oid(n): return f'{n:024x}'
def dt(month,day,hour=10): return datetime(2026,month,day,hour,tzinfo=timezone.utc).isoformat().replace('+00:00','Z')
users=[]
for i in range(25):
    users.append({'_id':{'$oid':oid(i+1)},'nom':['Amrani','Bennani','Idrissi','Alaoui','Tazi'][i%5],'prenom':f'Etudiant{i+1}','email':f'personne{i+1}@campus.example.com','passwordHash':DEMO_HASH,'role':'admin' if i<2 else ('agent' if i<6 else 'usager'),'actif':True,'creeLe':{'$date':dt(9,1)},'contact':{'telephone':f'06000000{i:02d}'}})
sites=[]; locations=[]
for si,name in enumerate(SITES,1):
    locs=[]
    for li,place in enumerate(PLACES,1):
        code=f'S{si}-L{li:02d}'; loc={'code':code,'nom':place,'zone':'Nord' if li<=4 else 'Sud'}; locs.append(loc); locations.append((code,place,name,si,li))
    sites.append({'_id':{'$oid':oid(100+si)},'nom':name,'type':'campus','adresse':f'Campus {si}','lieux':locs})
def desc(i): return {'titre':TITLES[i%6],'texte':TEXTS[i%6], 'categorie':CATS[i%6],'couleur':COLORS[i%4],'marque':BRANDS[i%4]}
def loc(i):
    si=i%3; li=i%8; return {'siteId':{'$oid':oid(101+si)},'site':SITES[si],'lieuCode':f'S{si+1}-L{li+1:02d}','lieu':PLACES[li]}
def photos(i):
    category=i%len(CATS)
    vector=[round(.8+((i%3)*.01),3) if j==category else round(.05+(((category+j)%4)*.01),3) for j in range(8)]
    return [{'url':f'https://example.invalid/photo-{i+1}.jpg','hash':f'hash-{i%10}','vecteur':vector}]
lost=[]; found=[]
for i in range(30):
    day=(i%25)+1; month=9+(i//8)%4; date=dt(month,day)
    d={'statut':['ouverte','appariee','cloturee'][i%3],'date':{'$date':date}}
    lost.append({'_id':{'$oid':oid(201+i)},'declarantId':{'$oid':oid(7 if i<8 else 7+i%19)},'description':desc(i),'datePerte':{'$date':date},'statut':['ouverte','appariee','cloturee'][i%3],'lieuPerte':loc(i),'photos':photos(i),'historiqueStatut':[d]})
    fdate=dt(month,day+1 if day<28 else day)
    found_status=['en_stock','reserve','restitue','archive'][i%4]
    history=[{'statut':'en_stock','date':{'$date':fdate}}]
    if found_status!='en_stock': history.append({'statut':found_status,'date':{'$date':dt(month,min(day+1,28))}})
    found.append({'_id':{'$oid':oid(301+i)},'trouvePar':{'$oid':oid(3+i%4)},'description':desc(i),'dateTrouve':{'$date':fdate},'statut':found_status,'lieuTrouve':loc(i),'emplacementStockage':f'Bureau {i%4+1}','photos':photos(i),'historiqueStatut':history})
matches=[]
for i in range(25): matches.append({'_id':{'$oid':oid(401+i)},'lostReportId':{'$oid':oid(201+i)},'foundItemId':{'$oid':oid(301+i)},'scoreTexte':.72,'scoreImage':.68,'scoreGlobal':round(.55+(i%9)*.05,2),'statut':['proposee','confirmee','rejetee','restituee'][i%4],'dateCalcul':{'$date':dt(12,(i%25)+1)}})
returns=[{'_id':{'$oid':oid(501+i)},'matchId':{'$oid':oid(401+i)},'agentId':{'$oid':oid(3+i%4)},'date':{'$date':dt(12,i+1)},'pieceIdentite':{'type':'CIN','numeroMasque':f'XX****{i}7'}} for i in range(8)]
audits=[{'_id':{'$oid':oid(601+i)},'userId':{'$oid':oid(i%25+1)},'action':'connexion_echec' if i%5==0 else ('connexion_reussie' if i%5==1 else 'consultation'),'ip':f'10.0.0.{i%254+1}','horodatage':{'$date':f'2026-12-10T{(i//60):02d}:{i%60:02d}:00Z'},'detail':{'resultat':'echec' if i%5==0 else 'succes'}} for i in range(60)]
data={'users':users,'sites':sites,'lost_reports':lost,'found_items':found,'matches':matches,'returns':returns,'audit_logs':audits,'locations':locations,'categories':CATS}
(OUT/'seed.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
collections=['users','sites','lost_reports','found_items','matches','returns','audit_logs']
mongo='''// Genere par scripts/generate_seed.py; identifiants synchronises avec Neo4j.\nconst d=db.getSiblingDB("objets_perdus");\nfor(const n of %s) d[n].deleteMany({});\nconst raw=%s;\nfunction cv(x){if(Array.isArray(x))return x.map(cv); if(x&&typeof x==="object"){if(x.$oid)return ObjectId(x.$oid);if(x.$date)return new Date(x.$date);for(const k of Object.keys(x))x[k]=cv(x[k]);}return x;}\nfor(const n of %s)d[n].insertMany(raw[n].map(cv));\nprintjson(Object.fromEntries(%s.map(n=>[n,d[n].countDocuments()])));\n'''%(json.dumps(collections),json.dumps(data,ensure_ascii=False,indent=2),json.dumps(collections),json.dumps(collections))
(ROOT/'scripts'/'mongo'/'donnees_test.js').write_text(mongo,encoding='utf8')
cy=[]
def q(s): cy.append(s)
for i,u in enumerate(users,1): q(f"MERGE (n:Utilisateur {{id:'{u['_id']['$oid']}'}}) SET n.role='{u['role']}',n.email='{u['email']}'")
for s in sites:
    sid=s['_id']['$oid']; q(f"MERGE (s:Site {{id:'{sid}'}}) SET s.nom='{s['nom']}',s.type='campus'")
    for l in s['lieux']:
        q(f"MERGE (l:Lieu {{code:'{l['code']}'}}) SET l.nom='{l['nom']}',l.zone='{l['zone']}' WITH l MATCH (s:Site {{id:'{sid}'}}) MERGE (l)-[:DANS_SITE]->(s)")
for i in range(23):
    a=locations[i]; b=locations[i+1]
    if a[3]==b[3]: q(f"MATCH (a:Lieu {{code:'{a[0]}'}}),(b:Lieu {{code:'{b[0]}'}}) MERGE (a)-[:PROCHE_DE {{distance_m:30}}]->(b)")
for c in CATS:q(f"MERGE (:Categorie {{nom:'{c}'}})")
for i,(p,o) in enumerate(zip(lost,found)):
    pid=p['_id']['$oid']; oid_=o['_id']['$oid']; uid=p['declarantId']['$oid']; agent=o['trouvePar']['$oid']; lp=p['lieuPerte']['lieuCode']; lo=o['lieuTrouve']['lieuCode']; cat=p['description']['categorie']; cat_o=o['description']['categorie']
    q(f"MERGE (p:Perte {{id:'{pid}'}}) SET p.statut='{p['statut']}',p.categorie='{cat}'")
    q(f"MATCH (u:Utilisateur {{id:'{uid}'}}),(p:Perte {{id:'{pid}'}}) MERGE (u)-[:A_DECLARE]->(p)")
    q(f"MATCH (p:Perte {{id:'{pid}'}}),(l:Lieu {{code:'{lp}'}}) MERGE (p)-[:PERDU_A]->(l)")
    q(f"MATCH (p:Perte {{id:'{pid}'}}),(c:Categorie {{nom:'{cat}'}}) MERGE (p)-[:DE_CATEGORIE]->(c)")
    q(f"MERGE (o:ObjetTrouve {{id:'{oid_}'}}) SET o.statut='{o['statut']}',o.categorie='{cat_o}'")
    q(f"MATCH (u:Utilisateur {{id:'{agent}'}}),(o:ObjetTrouve {{id:'{oid_}'}}) MERGE (u)-[:A_ENREGISTRE]->(o)")
    q(f"MATCH (o:ObjetTrouve {{id:'{oid_}'}}),(l:Lieu {{code:'{lo}'}}) MERGE (o)-[:TROUVE_A]->(l)")
    q(f"MATCH (o:ObjetTrouve {{id:'{oid_}'}}),(c:Categorie {{nom:'{cat_o}'}}) MERGE (o)-[:DE_CATEGORIE]->(c)")
    site_index=i%3; storage_code=f'S{site_index+1}-STOCK-{i%4+1}'
    q(f"MERGE (st:Lieu {{code:'{storage_code}'}}) SET st.nom='Bureau {i%4+1}',st.zone='Stockage' WITH st MATCH (s:Site {{id:'{oid(101+site_index)}'}}) MERGE (st)-[:DANS_SITE]->(s)")
    q(f"MATCH (o:ObjetTrouve {{id:'{oid_}'}}),(st:Lieu {{code:'{storage_code}'}}),(l:Lieu {{code:'{lo}'}}) MERGE (o)-[:STOCKE_DANS]->(st) MERGE (l)-[:PROCHE_DE {{distance_m:10}}]->(st)")
    if i<25:
        m=matches[i]; graph_status='confirmee' if m['scoreGlobal']>=.7 and m['statut']=='proposee' else m['statut']
        q(f"MATCH (p:Perte {{id:'{pid}'}}),(o:ObjetTrouve {{id:'{oid_}'}}) MERGE (p)-[r:CORRESPOND_A]->(o) SET r.score={m['scoreGlobal']},r.statut='{graph_status}'")
for i,r in enumerate(returns):
    m=matches[i]; uid=lost[i]['declarantId']['$oid']; q(f"MATCH (u:Utilisateur {{id:'{uid}'}}),(p:Perte {{id:'{m['lostReportId']['$oid']}'}}),(o:ObjetTrouve {{id:'{m['foundItemId']['$oid']}'}}) MERGE (u)-[:RECLAME {{date:date('2026-12-{i+1:02d}')}}]->(o) MERGE (p)-[:RESTITUE_A {{date:date('2026-12-{i+1:02d}')}}]->(u)")
(ROOT/'scripts'/'neo4j'/'02_donnees.cypher').write_text('// Genere par scripts/generate_seed.py; source commune scripts/data/seed.json.\n'+';\n'.join(cy)+';\n',encoding='utf8')
print(f"Fixtures ecrites: {len(users)} users, {len(lost)} pertes, {len(found)} objets, {len(matches)} matchs; bcrypt cost 12.")

