"""Rapprochement hybride texte/image/lieu/date et evaluation du jeu synthetique."""
from __future__ import annotations
from datetime import datetime, timezone
from math import sqrt
from pathlib import Path
import re, unicodedata
from typing import Iterable

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity

STOP_FR={"a","au","aux","avec","ce","ces","dans","de","des","du","elle","en","et","eux","il","je","la","le","les","leur","lui","ma","mais","me","meme","mes","moi","mon","ne","nos","notre","nous","on","ou","par","pas","pour","qu","que","qui","sa","se","ses","son","sur","ta","te","tes","toi","ton","tu","un","une","vos","votre","vous","est","sont"}
def normaliser(texte:str)->str:
    value=unicodedata.normalize("NFKD",texte.lower())
    value="".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+",value))
def contenu(d:dict)->str:
    return " ".join(str(d.get(k,"")) for k in ("titre","texte","categorie","couleur","marque"))
def score_texte(a:dict,b:dict)->float:
    vectorizer=TfidfVectorizer(preprocessor=normaliser,stop_words=list(STOP_FR))
    try:
        matrix=vectorizer.fit_transform([contenu(a),contenu(b)])
        return max(0.0,min(1.0,float(cosine_similarity(matrix[0],matrix[1])[0,0])))
    except ValueError: return 0.0
def _cosine(a:Iterable[float],b:Iterable[float])->float:
    x=np.asarray(list(a),dtype=float); y=np.asarray(list(b),dtype=float)
    if x.size==0 or y.size==0 or x.size!=y.size:return 0.0
    den=float(np.linalg.norm(x)*np.linalg.norm(y))
    if not den:return 0.0
    return max(0.0,min(1.0,(float(np.dot(x,y)/den)+1)/2))
def score_image(photos_a:list,photos_b:list)->float:
    va=[p.get("vecteur") for p in photos_a if isinstance(p.get("vecteur"),list)]
    vb=[p.get("vecteur") for p in photos_b if isinstance(p.get("vecteur"),list)]
    if not va or not vb:return 0.0
    return max(_cosine(a,b) for a in va for b in vb)
def embed_image(path:str|Path)->list[float]:
    """Descripteur de repli: histogrammes HSV quantifies et difference hash 8x8."""
    from PIL import Image
    image=Image.open(path).convert("HSV").resize((64,64))
    pixels=np.asarray(image,dtype=np.uint8)
    hist=[]
    for channel,bins in ((0,8),(1,4),(2,4)):
        counts,_=np.histogram(pixels[:,:,channel],bins=bins,range=(0,256)); hist.extend((counts/max(1,counts.sum())).tolist())
    gray=Image.open(path).convert("L").resize((9,8)); p=np.asarray(gray,dtype=np.int16); bits=(p[:,1:]>p[:,:-1]).astype(float).reshape(-1).tolist()
    return [float(x) for x in hist]+bits
def score_lieu(lieu_perte:str,lieu_trouve:str,neo4j_session=None)->float:
    if lieu_perte==lieu_trouve:return 1.0
    if neo4j_session is None:return 0.0
    try: row=neo4j_session.run("MATCH (a:Lieu {code:$a}),(b:Lieu {code:$b}) MATCH p=shortestPath((a)-[:PROCHE_DE*1..2]-(b)) RETURN length(p) AS d",a=lieu_perte,b=lieu_trouve).single()
    except Exception:return 0.0
    if not row:return 0.0
    return {1:.7,2:.4}.get(row["d"],0.0)
def score_date(perte:datetime,trouve:datetime)->float:
    if perte.tzinfo is None:perte=perte.replace(tzinfo=timezone.utc)
    if trouve.tzinfo is None:trouve=trouve.replace(tzinfo=timezone.utc)
    jours=(trouve-perte).total_seconds()/86400
    return max(0.0,1.0-jours/30.0) if 0<=jours<=60 else 0.0
def score_global(texte,image,lieu,date,image_absente=False):
    if image_absente:return .8*texte+.1*lieu+.1*date
    return .4*texte+.4*image+.1*lieu+.1*date
def _store_match(db,doc):
    key={"lostReportId":doc["lostReportId"],"foundItemId":doc["foundItemId"]}
    existing=db.matches.find_one(key)
    if existing:
        db.matches.update_one({"_id":existing["_id"]},{"$set":{k:v for k,v in doc.items() if k not in key}})
        doc["_id"]=existing["_id"]
    else:
        result=db.matches.insert_one(doc); doc["_id"]=result.inserted_id
    return doc
def trouver_candidats(db,perte:dict,neo4j_session=None,seuil=.70):
    cat=perte["description"]["categorie"]; date_perte=perte["datePerte"]
    start=date_perte; end=date_perte+__import__('datetime').timedelta(days=60)
    candidates=db.found_items.find({"description.categorie":cat,"statut":"en_stock","dateTrouve":{"$gte":start,"$lte":end}})
    results=[]
    for item in candidates:
        text=score_texte(perte["description"],item["description"]); image_absente=not perte.get("photos") or not item.get("photos")
        image=score_image(perte.get("photos",[]),item.get("photos",[])); place=score_lieu(perte["lieuPerte"]["lieuCode"],item["lieuTrouve"]["lieuCode"],neo4j_session); date=score_date(date_perte,item["dateTrouve"])
        global_score=score_global(text,image,place,date,image_absente)
        if global_score>=seuil:
            doc={"lostReportId":perte["_id"],"foundItemId":item["_id"],"scoreTexte":text,"scoreImage":image,"scoreLieu":place,"scoreDate":date,"scoreGlobal":global_score,"imageAbsente":image_absente,"statut":"proposee","dateCalcul":datetime.now(timezone.utc)}
            doc=_store_match(db,doc); results.append(doc)
            if neo4j_session:
                neo4j_session.run("MATCH (p:Perte {id:$pid}),(o:ObjetTrouve {id:$oid}) MERGE (p)-[r:CORRESPOND_A]->(o) SET r.score=$score,r.statut=$statut",pid=str(perte["_id"]),oid=str(item["_id"]),score=global_score,statut="proposee")
    return results

def trouver_declarations_pour_objet(db,item:dict,neo4j_session=None,seuil=.70):
    from datetime import timedelta
    date_trouve=item["dateTrouve"]; start=date_trouve-timedelta(days=60)
    candidates=db.lost_reports.find({"description.categorie":item["description"]["categorie"],"statut":"ouverte","datePerte":{"$gte":start,"$lte":date_trouve}})
    results=[]
    for perte in candidates:
        text=score_texte(perte["description"],item["description"]); image_absente=not perte.get("photos") or not item.get("photos")
        image=score_image(perte.get("photos",[]),item.get("photos",[])); place=score_lieu(perte["lieuPerte"]["lieuCode"],item["lieuTrouve"]["lieuCode"],neo4j_session); date=score_date(perte["datePerte"],date_trouve)
        global_score=score_global(text,image,place,date,image_absente)
        if global_score>=seuil:
            doc={"lostReportId":perte["_id"],"foundItemId":item["_id"],"scoreTexte":text,"scoreImage":image,"scoreLieu":place,"scoreDate":date,"scoreGlobal":global_score,"imageAbsente":image_absente,"statut":"proposee","dateCalcul":datetime.now(timezone.utc)}
            doc=_store_match(db,doc); results.append(doc)
            if neo4j_session: neo4j_session.run("MATCH (p:Perte {id:$pid}),(o:ObjetTrouve {id:$oid}) MERGE (p)-[r:CORRESPOND_A]->(o) SET r.score=$score,r.statut=$statut",pid=str(perte["_id"]),oid=str(item["_id"]),score=global_score,statut="proposee")
    return results
