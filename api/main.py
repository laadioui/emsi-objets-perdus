"""API FastAPI securisee du prototype Objets perdus et trouves."""
from __future__ import annotations
import os, re, time
from datetime import datetime, timedelta, timezone
from typing import Literal, Any
from pathlib import Path

import bcrypt
from dotenv import load_dotenv
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException, Request, Depends, Header
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from jose import jwt, JWTError
from bson import ObjectId
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError
from neo4j import GraphDatabase
from ia.matching import trouver_candidats, trouver_declarations_pour_objet

app=FastAPI(title="Objets perdus et trouves",version="1.0.0")
load_dotenv(Path(__file__).resolve().parents[1]/".env")
JWT_ALGORITHM="HS256"; TOKEN_MINUTES=60
_login_tentatives:dict[str,list[float]]={}

def client(request:Request)->MongoClient:
    if hasattr(request.app.state,"mongo_client"): return request.app.state.mongo_client
    if not hasattr(request.app.state,"_mongo_client"):
        request.app.state._mongo_client=MongoClient(os.getenv("MONGO_URI","mongodb://localhost:27017/?replicaSet=rs0"),serverSelectionTimeoutMS=1200)
    return request.app.state._mongo_client
def database(request:Request):
    if hasattr(request.app.state,"db"): return request.app.state.db
    return client(request).get_database("objets_perdus")
def audit(db,user_id,action,ip,detail,session=None):
    options={"session":session} if session is not None else {}
    db.audit_logs.insert_one({"userId":user_id,"action":action,"ip":ip or "unknown","horodatage":datetime.now(timezone.utc),"detail":detail},**options)
def _reject_operators(value:Any):
    if isinstance(value,dict):
        for key,item in value.items():
            if key.startswith("$") or "." in key: raise ValueError("cles de filtre interdites")
            _reject_operators(item)
    elif isinstance(value,list):
        for item in value: _reject_operators(item)
class Input(BaseModel):
    model_config=ConfigDict(extra="forbid")
    @model_validator(mode="before")
    @classmethod
    def securiser_cles(cls,value):
        _reject_operators(value)
        return value
class Inscription(Input):
    nom:str=Field(min_length=1,max_length=100); prenom:str=Field(min_length=1,max_length=100)
    email:EmailStr; mot_de_passe:str=Field(min_length=10,max_length=128); telephone:str|None=None
class Identifiants(Input):
    email:EmailStr; mot_de_passe:str=Field(min_length=1,max_length=128)
class Description(Input):
    titre:str=Field(min_length=1,max_length=120); texte:str=Field(min_length=1,max_length=2000)
    categorie:Literal["cles","electronique","sac","carte","vetement","accessoire"]
    couleur:str=Field(min_length=1,max_length=60); marque:str=Field(default="Inconnue",max_length=80)
class Declaration(Input):
    description:Description; datePerte:datetime; siteId:str; lieuCode:str; photos:list[dict]=Field(default_factory=list)
class ObjetTrouve(Input):
    description:Description; dateTrouve:datetime; siteId:str; lieuCode:str; emplacementStockage:str; photos:list[dict]=Field(default_factory=list)
class Decision(Input): statut:Literal["confirmee","rejetee"]
class Restitution(Input): matchId:str; numeroIdentite:str=Field(min_length=4,max_length=80)

def _who(authorization:str|None=Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401,"Authentification requise")
    try:
        claims=jwt.decode(authorization[7:],_secret(),algorithms=[JWT_ALGORITHM]); uid=claims.get("sub"); role=claims.get("role")
        if not uid or role not in {"usager","agent","admin"}: raise ValueError()
        return {"id":ObjectId(uid),"role":role}
    except (JWTError,ValueError,TypeError): raise HTTPException(401,"Jeton invalide ou expire")
def _role(*roles):
    def dep(user=Depends(_who)):
        if user["role"] not in roles: raise HTTPException(403,"Acces interdit")
        return user
    return dep
def _token(user):
    now=datetime.now(timezone.utc)
    return jwt.encode({"sub":str(user["_id"]),"role":user["role"],"iat":now,"exp":now+timedelta(minutes=TOKEN_MINUTES)},_secret(),algorithm=JWT_ALGORITHM)
def _secret():
    value=os.getenv("JWT_SECRET")
    if not value or len(value)<32: raise RuntimeError("JWT_SECRET doit contenir au moins 32 caracteres")
    return value
def _public(user):
    return {k:user[k] for k in ("_id","nom","prenom","email","role") if k in user} | {"_id":str(user["_id"])}
def _audit_ip(request): return request.client.host if request.client else "unknown"
def _encode(value): return jsonable_encoder(value,custom_encoder={ObjectId:str})
@contextmanager
def _graph_session(request):
    driver=getattr(request.app.state,"neo4j_driver",None)
    created=False
    uri=os.getenv("NEO4J_URI")
    if driver is None and uri:
        password=os.getenv("NEO4J_PASSWORD")
        if not password: raise RuntimeError("NEO4J_PASSWORD doit etre configure")
        driver=GraphDatabase.driver(uri,auth=(os.getenv("NEO4J_USER","neo4j"),password)); created=True
    if driver is None:
        yield None; return
    try:
        with driver.session() as session: yield session
    finally:
        if created: driver.close()
def _sync_graph_decision(request,match,status):
    try:
        with _graph_session(request) as session:
            if session:
                session.run("MATCH (p:Perte {id:$pid})-[r:CORRESPOND_A]->(o:ObjetTrouve {id:$oid}) SET r.statut=$statut",pid=str(match["lostReportId"]),oid=str(match["foundItemId"]),statut=status)
                if status=="restituee":
                    session.run("MATCH (u:Utilisateur)-[:A_DECLARE]->(p:Perte {id:$pid}),(p)-[:CORRESPOND_A]->(o:ObjetTrouve) MERGE (p)-[r:RESTITUE_A]->(u) SET r.date=date() MERGE (u)-[c:RECLAME]->(o) SET c.date=date()",pid=str(match["lostReportId"]))
    except Exception: pass
def _graph_report(session,user,report,site):
    if not session:return
    session.run("MERGE (u:Utilisateur {id:$uid}) SET u.role=$role,u.email=$email MERGE (p:Perte {id:$pid}) SET p.statut=$status,p.categorie=$category MERGE (s:Site {id:$sid}) SET s.nom=$siteName,s.type=$siteType MERGE (l:Lieu {code:$placeCode}) SET l.nom=$placeName MERGE (l)-[:DANS_SITE]->(s) MERGE (u)-[:A_DECLARE]->(p) MERGE (p)-[:PERDU_A]->(l) MERGE (c:Categorie {nom:$category}) MERGE (p)-[:DE_CATEGORIE]->(c)",uid=str(user["id"]),role=user["role"],email=user.get("email",""),pid=str(report["_id"]),status=report["statut"],category=report["description"]["categorie"],sid=str(site["_id"]),siteName=site["nom"],siteType=site["type"],placeCode=report["lieuPerte"]["lieuCode"],placeName=next((x["nom"] for x in site.get("lieux",[]) if x["code"]==report["lieuPerte"]["lieuCode"]),report["lieuPerte"]["lieuCode"]))
def _graph_found(session,user,item,site):
    if not session:return
    site_id=str(site["_id"]); room=re.sub(r"[^A-Za-z0-9_-]","-",item["emplacementStockage"])
    session.run("MERGE (u:Utilisateur {id:$uid}) SET u.role=$role,u.email=$email MERGE (o:ObjetTrouve {id:$oid}) SET o.statut=$status,o.categorie=$category MERGE (s:Site {id:$sid}) SET s.nom=$siteName,s.type=$siteType MERGE (l:Lieu {code:$placeCode}) SET l.nom=$placeName MERGE (l)-[:DANS_SITE]->(s) MERGE (st:Lieu {code:$storageCode}) SET st.nom=$storageName,st.zone='Stockage' MERGE (st)-[:DANS_SITE]->(s) MERGE (l)-[:PROCHE_DE {distance_m:10}]->(st) MERGE (u)-[:A_ENREGISTRE]->(o) MERGE (o)-[:TROUVE_A]->(l) MERGE (o)-[:STOCKE_DANS]->(st) MERGE (c:Categorie {nom:$category}) MERGE (o)-[:DE_CATEGORIE]->(c)",uid=str(user["id"]),role=user["role"],email=user.get("email",""),oid=str(item["_id"]),status=item["statut"],category=item["description"]["categorie"],sid=site_id,siteName=site["nom"],siteType=site["type"],placeCode=item["lieuTrouve"]["lieuCode"],placeName=next((x["nom"] for x in site.get("lieux",[]) if x["code"]==item["lieuTrouve"]["lieuCode"]),item["lieuTrouve"]["lieuCode"]),storageCode=f"{site_id}-STOCK-{room}",storageName=item["emplacementStockage"])
def _safe_obj_id(value):
    if not ObjectId.is_valid(value): raise HTTPException(404,"Element introuvable")
    return ObjectId(value)

@app.post("/auth/register",status_code=201)
def register(body:Inscription,request:Request,db=Depends(database)):
    user={"nom":body.nom,"prenom":body.prenom,"email":str(body.email).lower(),"passwordHash":bcrypt.hashpw(body.mot_de_passe.encode(),bcrypt.gensalt(rounds=12)).decode(),"role":"usager","actif":True,"creeLe":datetime.now(timezone.utc),"contact":{"telephone":body.telephone}}
    try: db.users.insert_one(user)
    except DuplicateKeyError: raise HTTPException(409,"Adresse deja utilisee")
    return _public(user)

@app.post("/auth/login")
def login(body:Identifiants,request:Request,db=Depends(database)):
    ip=_audit_ip(request); now=time.time(); times=[x for x in _login_tentatives.get(ip,[]) if now-x<60]
    if len(times)>=5: raise HTTPException(429,"Trop de tentatives")
    times.append(now); _login_tentatives[ip]=times
    user=db.users.find_one({"email":str(body.email).lower()})
    ok=bool(user and user.get("actif") and bcrypt.checkpw(body.mot_de_passe.encode(),user.get("passwordHash","").encode()))
    audit(db,user.get("_id") if user else None,"connexion_reussie" if ok else "connexion_echec",ip,{"resultat":"succes" if ok else "echec"})
    if not ok: raise HTTPException(401,"Identifiants invalides")
    return {"access_token":_token(user),"token_type":"bearer","expires_in":3600,"utilisateur":_public(user)}

@app.post("/declarations",status_code=201)
def create_report(body:Declaration,request:Request,user=Depends(_role("usager")),db=Depends(database)):
    site=db.sites.find_one({"_id":_safe_obj_id(body.siteId)})
    if not site: raise HTTPException(404,"Site introuvable")
    if not any(x["code"]==body.lieuCode for x in site.get("lieux",[])): raise HTTPException(422,"Lieu absent du site")
    report={"declarantId":user["id"],"description":body.description.model_dump(),"datePerte":body.datePerte,"statut":"ouverte","lieuPerte":{"siteId":site["_id"],"site":site["nom"],"lieuCode":body.lieuCode,"lieu":next(x["nom"] for x in site["lieux"] if x["code"]==body.lieuCode)},"photos":body.photos,"historiqueStatut":[{"statut":"ouverte","date":datetime.now(timezone.utc)}]}
    result=db.lost_reports.insert_one(report); report["_id"]=result.inserted_id
    try:
        with _graph_session(request) as session:
            dbuser=db.users.find_one({"_id":user["id"]}) or user
            _graph_report(session,dbuser,report,site)
            matches=trouver_candidats(db,report,session)
    except Exception: matches=trouver_candidats(db,report,None)
    for match in matches: audit(db,report["declarantId"],"notification_correspondance_simulee",_audit_ip(request),{"matchId":str(match["_id"])})
    return {"id":str(result.inserted_id),"statut":"ouverte","correspondances":_encode(matches)}

@app.get("/declarations/mes")
def my_reports(user=Depends(_role("usager")),db=Depends(database)):
    return _encode(list(db.lost_reports.find({"declarantId":user["id"]},{"declarantId":0})))

@app.post("/objets-trouves",status_code=201)
def create_found(body:ObjetTrouve,request:Request,user=Depends(_role("agent")),db=Depends(database)):
    site=db.sites.find_one({"_id":_safe_obj_id(body.siteId)})
    if not site: raise HTTPException(404,"Site introuvable")
    if not any(x["code"]==body.lieuCode for x in site.get("lieux",[])): raise HTTPException(422,"Lieu absent du site")
    item={"trouvePar":user["id"],"description":body.description.model_dump(),"dateTrouve":body.dateTrouve,"statut":"en_stock","lieuTrouve":{"siteId":site["_id"],"site":site["nom"],"lieuCode":body.lieuCode,"lieu":next(x["nom"] for x in site["lieux"] if x["code"]==body.lieuCode)},"emplacementStockage":body.emplacementStockage,"photos":body.photos,"historiqueStatut":[{"statut":"en_stock","date":datetime.now(timezone.utc)}]}
    result=db.found_items.insert_one(item); item["_id"]=result.inserted_id
    try:
        with _graph_session(request) as session:
            dbuser=db.users.find_one({"_id":user["id"]}) or user
            _graph_found(session,dbuser,item,site)
            matches=trouver_declarations_pour_objet(db,item,session)
    except Exception: matches=trouver_declarations_pour_objet(db,item,None)
    for match in matches:
        perte=db.lost_reports.find_one({"_id":match["lostReportId"]})
        if perte: audit(db,perte["declarantId"],"notification_correspondance_simulee",_audit_ip(request),{"matchId":str(match["_id"])})
    return {"id":str(result.inserted_id),"statut":"en_stock","correspondances":_encode(matches)}

@app.get("/objets-trouves")
def find_found(statut:Literal["en_stock","reserve","restitue","archive"]|None=None,categorie:Literal["cles","electronique","sac","carte","vetement","accessoire"]|None=None,user=Depends(_role("agent","admin")),db=Depends(database)):
    query={}
    if statut: query["statut"]=statut
    if categorie: query["description.categorie"]=categorie
    return _encode(list(db.found_items.find(query)))

@app.patch("/correspondances/{match_id}")
def decide(match_id:str,body:Decision,request:Request,user=Depends(_role("agent")),db=Depends(database)):
    ident=_safe_obj_id(match_id)
    match=db.matches.find_one_and_update({"_id":ident,"statut":"proposee"},{"$set":{"statut":body.statut,"dateDecision":datetime.now(timezone.utc),"agentId":user["id"]}},return_document=ReturnDocument.AFTER)
    if not match: raise HTTPException(404,"Correspondance introuvable ou deja traitee")
    _sync_graph_decision(request,match,body.statut)
    audit(db,user["id"],"correspondance_decision",_audit_ip(request),{"matchId":match_id,"statut":body.statut})
    return {"id":match_id,"statut":match["statut"]}

def _transaction_restitution(session,db,match_id,agent_id,numero,ip):
    def apply(s):
        match=db.matches.find_one({"_id":match_id,"statut":"confirmee"},session=s)
        if not match: raise HTTPException(409,"Correspondance non confirmee")
        item=db.found_items.find_one({"_id":match["foundItemId"],"statut":{"$in":["en_stock","reserve"]}},session=s)
        if not item: raise HTTPException(409,"Objet non disponible")
        report=db.lost_reports.find_one({"_id":match["lostReportId"]},session=s)
        if not report: raise HTTPException(409,"Declaration associee introuvable")
        now=datetime.now(timezone.utc)
        db.found_items.update_one({"_id":item["_id"]},{"$set":{"statut":"restitue"},"$push":{"historiqueStatut":{"statut":"restitue","date":now}}},session=s)
        db.lost_reports.update_one({"_id":report["_id"]},{"$set":{"statut":"cloturee"},"$push":{"historiqueStatut":{"statut":"cloturee","date":now}}},session=s)
        db.matches.update_one({"_id":match_id},{"$set":{"statut":"restituee"}},session=s)
        db.returns.insert_one({"matchId":match_id,"agentId":agent_id,"date":now,"pieceIdentite":{"type":"CIN","numeroMasque":"*"*max(0,len(numero)-4)+numero[-4:] }},session=s)
        audit(db,agent_id,"restitution_enregistree",ip,{"matchId":str(match_id)},session=s)
    session.with_transaction(apply)

@app.post("/restitutions",status_code=201)
def return_item(body:Restitution,request:Request,user=Depends(_role("agent")),db=Depends(database)):
    match_id=_safe_obj_id(body.matchId); c=client(request)
    try:
        with c.start_session() as session: _transaction_restitution(session,db,match_id,user["id"],body.numeroIdentite,_audit_ip(request))
    except HTTPException: raise
    except Exception as exc: raise HTTPException(503,"Transaction indisponible") from exc
    match=db.matches.find_one({"_id":match_id})
    _sync_graph_decision(request,match,"restituee")
    return {"matchId":body.matchId,"statut":"restituee"}

@app.get("/stats/tableau-de-bord")
def dashboard(user=Depends(_role("admin")),db=Depends(database)):
    return _encode({"objetsParSiteCategorie":list(db.found_items.aggregate([{"$match":{"dateTrouve":{"$gte":datetime(2026,12,1,tzinfo=timezone.utc)}}},{"$group":{"_id":{"site":"$lieuTrouve.site","categorie":"$description.categorie"},"total":{"$sum":1}}},{"$sort":{"total":-1}}])),"categoriesPerdues":list(db.lost_reports.aggregate([{"$group":{"_id":"$description.categorie","total":{"$sum":1}}},{"$sort":{"total":-1}},{"$limit":5}])),"couleursParCategorie":list(db.lost_reports.aggregate([{"$group":{"_id":{"categorie":"$description.categorie","couleur":"$description.couleur"},"total":{"$sum":1}}},{"$sort":{"total":-1}},{"$limit":5}]))})

@app.get("/audit")
def read_audit(user=Depends(_role("admin")),db=Depends(database)):
    return _encode(list(db.audit_logs.find().sort("horodatage",-1).limit(200)))

@app.put("/admin/utilisateurs/{user_id}/role")
def change_role(user_id:str,role:Literal["usager","agent","admin"],request:Request,user=Depends(_role("admin")),db=Depends(database)):
    target=_safe_obj_id(user_id); updated=db.users.find_one_and_update({"_id":target},{"$set":{"role":role}},return_document=ReturnDocument.AFTER)
    if not updated: raise HTTPException(404,"Utilisateur introuvable")
    audit(db,user["id"],"role_modifie",_audit_ip(request),{"userId":user_id,"nouveauRole":role})
    return _public(updated)
