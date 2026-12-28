from datetime import datetime, timedelta, timezone
import pytest
import mongomock
from bson import ObjectId
from ia.matching import score_texte,score_image,score_date,score_global,trouver_candidats

def test_tfidf_and_photo_similarity():
    a={"titre":"cles noires","texte":"petit trousseau","categorie":"cles","couleur":"noir","marque":"Inconnue"}
    assert score_texte(a,a)==pytest.approx(1.0)
    assert score_image([{"vecteur":[1,0,1]}],[{"vecteur":[1,0,1]}])==pytest.approx(1.0)
    assert score_global(.9,.8,.7,.6)==.81

def test_date_window_and_candidate_persisted():
    db=mongomock.MongoClient().db
    lost_id,found_id=ObjectId(),ObjectId(); now=datetime(2026,12,1,tzinfo=timezone.utc)
    desc={"titre":"trousseau cles","texte":"deux cles noires","categorie":"cles","couleur":"noir","marque":"Inconnue"}
    lost={"_id":lost_id,"description":desc,"datePerte":now,"lieuPerte":{"lieuCode":"L1"},"photos":[{"vecteur":[1,0,1]}]}
    found={"_id":found_id,"description":desc,"dateTrouve":now+timedelta(days=1),"lieuTrouve":{"lieuCode":"L1"},"photos":[{"vecteur":[1,0,1]}],"statut":"en_stock"}
    db.found_items.insert_one(found);db.lost_reports.insert_one(lost)
    matches=trouver_candidats(db,lost,seuil=.7)
    assert len(matches)==1 and matches[0]["scoreGlobal"]>=.7
    assert db.matches.count_documents({"lostReportId":lost_id,"foundItemId":found_id})==1
    assert len(trouver_candidats(db,lost,seuil=.7))==1

def test_missing_image_redistributes_weight_to_text():
    assert score_global(.8,0,.5,.5,image_absente=True)==pytest.approx(.74)
