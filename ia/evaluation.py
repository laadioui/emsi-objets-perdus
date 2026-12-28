"""Evaluation deterministe sur paires etiquettees du jeu synthetique."""
import json
from datetime import datetime
from pathlib import Path
from matching import score_texte,score_image,score_global,score_date
from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'.env')
data=json.loads((ROOT/'scripts/data/seed.json').read_text(encoding='utf8'))
def date(v): return datetime.fromisoformat(v['$date'].replace('Z','+00:00'))
pertes=data['lost_reports']; objets=data['found_items']; pairs=[]
for i,perte in enumerate(pertes[:25]):
    pairs.append((perte,objets[i],1))
    wanted=perte['description']['categorie']; dperte=date(perte['datePerte']); negatives=[]
    for off in range(1,30):
        obj=objets[(i+off)%len(objets)]
        delta=(date(obj['dateTrouve'])-dperte).total_seconds()/86400
        if obj['description']['categorie']==wanted and 0<delta<=60 and obj['_id']!=objets[i]['_id']:
            negatives.append(obj)
    for obj in negatives:pairs.append((perte,obj,0))
assert sum(y for _,_,y in pairs)>=20 and sum(1-y for _,_,y in pairs)>=40
rows=[]; uri=__import__('os').getenv('NEO4J_URI'); driver=None
if uri: driver=GraphDatabase.driver(uri,auth=(__import__('os').getenv('NEO4J_USER','neo4j'),__import__('os').getenv('NEO4J_PASSWORD','')))
try:
    session=driver.session() if driver else None
    try:
        for perte,obj,label in pairs:
            st=score_texte(perte['description'],obj['description']); si=score_image(perte['photos'],obj['photos']); sd=score_date(date(perte['datePerte']),date(obj['dateTrouve']))
            sl=0.0
            if session:
                from matching import score_lieu
                sl=score_lieu(perte['lieuPerte']['lieuCode'],obj['lieuTrouve']['lieuCode'],session)
            sg=score_global(st,si,sl,sd)
            rows.append({'perteId':perte['_id']['$oid'],'objetId':obj['_id']['$oid'],'label':label,'scoreTexte':st,'scoreImage':si,'scoreLieu':sl,'scoreDate':sd,'scoreGlobal':sg})
    finally:
        if session: session.close()
finally:
    if driver: driver.close()
summary={}
for threshold in (.60,.70,.80):
    tp=sum(r['label']==1 and r['scoreGlobal']>=threshold for r in rows); fp=sum(r['label']==0 and r['scoreGlobal']>=threshold for r in rows); fn=sum(r['label']==1 and r['scoreGlobal']<threshold for r in rows)
    summary[f'{threshold:.2f}']={'seuil':threshold,'TP':tp,'FP':fp,'FN':fn,'precision':tp/(tp+fp) if tp+fp else 0.0,'rappel':tp/(tp+fn) if tp+fn else 0.0}
out={'methode':'25 associations positives de fixture et toutes les paires négatives admissibles de même catégorie/date; lieux interrogés dans Neo4j lorsque disponible; les vecteurs photo des fixtures sont synthétiques, ce jeu ne mesure pas la qualité d’un modèle de vision réel.','nombrePaires':len(rows),'positives':sum(r['label'] for r in rows),'negatives':sum(1-r['label'] for r in rows),'lieuNeo4jUtilise':bool(uri),'seuils':summary,'paires':rows}
(ROOT/'ia/evaluation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in out.items() if k!='paires'},ensure_ascii=False,indent=2))
