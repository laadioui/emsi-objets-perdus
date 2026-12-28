from __future__ import annotations
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import secrets

import bcrypt, mongomock, pytest
from fastapi.testclient import TestClient
from bson import ObjectId
from jose import jwt

from api import main
TEST_PASSWORD=secrets.token_urlsafe(16)

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET",secrets.token_urlsafe(48))
    mongo=mongomock.MongoClient(); db=mongo.objets_perdus
    app=main.app; app.state.db=db; app.state.mongo_client=mongo
    main._login_tentatives.clear()
    app.dependency_overrides.clear()
    return TestClient(app)

def add_user(db,role="usager",email="a@campus.example.com"):
    uid=ObjectId(); db.users.insert_one({"_id":uid,"nom":"Test","prenom":"Usager","email":email,"passwordHash":bcrypt.hashpw(TEST_PASSWORD.encode(),bcrypt.gensalt(rounds=12)).decode(),"role":role,"actif":True})
    return uid
def bearer(uid,role="usager",exp=None):
    payload={"sub":str(uid),"role":role,"exp":exp or datetime.now(timezone.utc)+timedelta(hours=1)}
    return {"Authorization":"Bearer "+jwt.encode(payload,main._secret(),algorithm="HS256")}

def test_auth_success_failure_and_audit(client):
    db=main.app.state.db; uid=add_user(db)
    ok=client.post("/auth/login",json={"email":"a@campus.example.com","mot_de_passe":TEST_PASSWORD})
    assert ok.status_code==200 and "access_token" in ok.json() and "passwordHash" not in ok.text
    bad=client.post("/auth/login",json={"email":"a@campus.example.com","mot_de_passe":"incorrect-password"})
    unknown=client.post("/auth/login",json={"email":"absent@campus.example.com","mot_de_passe":"incorrect-password"})
    assert bad.status_code==unknown.status_code==401 and bad.json()["detail"]==unknown.json()["detail"]
    logs=list(db.audit_logs.find({"action":{"$in":["connexion_reussie","connexion_echec"]}}))
    assert len(logs)==3 and logs[0]["ip"]

def test_expired_token_rejected(client):
    uid=ObjectId(); headers=bearer(uid,exp=datetime.now(timezone.utc)-timedelta(seconds=2))
    assert client.get("/declarations/mes",headers=headers).status_code==401

def test_user_cannot_read_audit(client):
    uid=add_user(main.app.state.db)
    assert client.get("/audit",headers=bearer(uid)).status_code==403

def test_nosql_operator_injection_rejected(client):
    response=client.post("/auth/login",json={"email":{"$ne":None},"mot_de_passe":"anything-long"})
    assert response.status_code==422

def test_register_hashes_password_with_bcrypt_cost_12(client):
    r=client.post("/auth/register",json={"nom":"Test","prenom":"Usager","email":"nouveau@campus.example.com","mot_de_passe":TEST_PASSWORD})
    assert r.status_code==201 and "passwordHash" not in r.text
    user=main.app.state.db.users.find_one({"email":"nouveau@campus.example.com"})
    assert user["passwordHash"].startswith("$2b$12$") and bcrypt.checkpw(TEST_PASSWORD.encode(),user["passwordHash"].encode())

def test_login_rate_limit_is_five_per_minute(client):
    payload={"email":"absent@campus.example.com","mot_de_passe":TEST_PASSWORD}
    responses=[client.post("/auth/login",json=payload) for _ in range(6)]
    assert [r.status_code for r in responses]==[401,401,401,401,401,429]

def test_role_change_is_admin_only_and_audited(client):
    db=main.app.state.db; admin=add_user(db,role="admin"); target=add_user(db,email="c@campus.example.com")
    denied=client.put(f"/admin/utilisateurs/{target}/role?role=agent",headers=bearer(target))
    allowed=client.put(f"/admin/utilisateurs/{target}/role?role=agent",headers=bearer(admin,"admin"))
    assert denied.status_code==403 and allowed.status_code==200
    log=db.audit_logs.find_one({"action":"role_modifie"})
    assert log["userId"]==admin and log["detail"]["nouveauRole"]=="agent" and log["ip"]

def test_user_sees_only_owned_reports(client):
    db=main.app.state.db; owner=add_user(db); stranger=add_user(db,email="b@campus.example.com")
    db.lost_reports.insert_one({"declarantId":owner,"description":{"titre":"cles"}})
    own=client.get("/declarations/mes",headers=bearer(owner))
    other=client.get("/declarations/mes",headers=bearer(stranger))
    assert len(own.json())==1 and other.json()==[]

class CollectionFacade:
    def __init__(self,collection,fail_insert=False): self.collection=collection; self.fail_insert=fail_insert
    def find_one(self,*a,**kw): kw.pop("session",None); return self.collection.find_one(*a,**kw)
    def update_one(self,*a,**kw): kw.pop("session",None); return self.collection.update_one(*a,**kw)
    def insert_one(self,*a,**kw):
        kw.pop("session",None)
        if self.fail_insert: raise RuntimeError("simulated failure")
        return self.collection.insert_one(*a,**kw)
class TxDB:
    def __init__(self,db,fail_audit=False): self.db=db; self.fail_audit=fail_audit
    def __getattr__(self,name): return CollectionFacade(getattr(self.db,name),self.fail_audit and name=="audit_logs")
class FakeSession:
    def __init__(self,db): self.db=db; self.used=False
    def with_transaction(self,fn):
        before={n:list(self.db[n].find()) for n in self.db.list_collection_names()}; self.used=True
        try: fn(self)
        except Exception:
            for n in self.db.list_collection_names(): self.db[n].delete_many({})
            for n,rows in before.items():
                if rows: self.db[n].insert_many(rows)
            raise

def _return_setup(db):
    match=ObjectId(); item=ObjectId(); agent=ObjectId(); report=ObjectId()
    db.matches.insert_one({"_id":match,"foundItemId":item,"lostReportId":report,"statut":"confirmee"})
    db.found_items.insert_one({"_id":item,"statut":"en_stock","historiqueStatut":[]})
    db.lost_reports.insert_one({"_id":report,"statut":"appariee","historiqueStatut":[]})
    return match,item,agent,report

def test_restitution_updates_as_one_transaction(client):
    db=main.app.state.db; mid,item,agent,report=_return_setup(db); session=FakeSession(db)
    main._transaction_restitution(session,TxDB(db),mid,agent,"123456789","127.0.0.1")
    assert session.used and db.matches.find_one({"_id":mid})["statut"]=="restituee"
    assert db.found_items.find_one({"_id":item})["statut"]=="restitue" and db.returns.count_documents({})==1
    assert db.lost_reports.find_one({"_id":report})["statut"]=="cloturee"

def test_restitution_rolls_back_all_documents_on_failure(client):
    db=main.app.state.db; mid,item,agent,report=_return_setup(db); session=FakeSession(db)
    with pytest.raises(RuntimeError): main._transaction_restitution(session,TxDB(db,fail_audit=True),mid,agent,"123456789","127.0.0.1")
    assert db.matches.find_one({"_id":mid})["statut"]=="confirmee"
    assert db.found_items.find_one({"_id":item})["statut"]=="en_stock" and db.returns.count_documents({})==0
    assert db.lost_reports.find_one({"_id":report})["statut"]=="appariee"
