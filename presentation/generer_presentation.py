from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pathlib import Path
from PIL import Image
OUT=Path(__file__).parent; prs=Presentation(); prs.slide_width=Inches(13.33); prs.slide_height=Inches(7.5)
ROOT=OUT.parent
slides=[
('Objets perdus et trouvés','Projet NoSQL • Équipe : [NOM A] et [NOM B] • [ÉTABLISSEMENT]'),
('Un problème de dispersion','Déclarations et objets trouvés sont consignés séparément. Trois sites, plusieurs dépôts et des recherches manuelles compliquent le rapprochement.'),
('Solution proposée','Centraliser déclaration, inventaire, suggestions et restitution. Un agent garde la décision finale et la trace de remise.'),
('Deux bases, deux modèles','MongoDB : documents métier et transactions. Neo4j : lieux proches, acteurs, parcours et restitutions.'),
('Architecture et rôles','Usager : déclarer et consulter ses dossiers. Agent : inventaire et décisions. Admin : statistiques, audit et rôles.'),
('Modèle documentaire','Sept collections; photos, lieux et historiques embarqués. Identifiants et liens du cycle de vie référencés. JSON Schema et index.'),
('Modèle graphe','Utilisateur, Perte, ObjetTrouve, Lieu, Site, Categorie. Onze relations métier, dont PROCHE_DE et STOCKE_DANS.'),
('Sécurité testée','bcrypt coût 12 • JWT HS256 (1 h) • contrôle du propriétaire et du rôle • rejet des clés d’injection • 13 tests réussis.'),
('Rapprochement expérimental','0,4 texte + 0,4 image + 0,1 lieu + 0,1 date. Descripteur HSV/hash léger; fixtures image synthétiques.'),
('Requêtes MongoDB','25 requêtes : CRUD, filtres, tableaux, $lookup, agrégations, explain, audit. 6 requêtes Cypher pour les parcours.'),
('Performance observée','Q19 : 33→2 documents examinés. Q20 : 25→1. Q21 : 60→3. COLLSCAN avant, IXSCAN après index.'),
('Graphe en action','C01 : 20 lignes, 610 DbHits (PROFILE). C03 : 8 réclamations. C05 : chemin entre perte et stockage.'),
('Démonstration du parcours','Déclarer une perte → examiner une suggestion → valider comme agent → enregistrer la restitution.'),
('Difficultés et limites','Docker indisponible : bases locales utilisées. Java 25 signale un avertissement. Petit jeu synthétique; sorties shell rendues en fiches.'),
('Résultats et perspectives','66 paires : précision au seuil 0,70 = 0,417; rappel = 1,00. Mesurer sur vraies photos, ajouter UI et reprise inter-bases.'),
('Questions','Merci. Questions du jury.')]
figures={2:'02_cas_utilisation_global.png',4:'01_architecture.png',5:'08_modele_mongodb.png',6:'09_modele_neo4j_soutenance.png',8:'10_flux_module_ia_soutenance.png',12:'06_sequence_restitution.png'}
def add_fit(slide,path,left,top,maxw,maxh):
    w,h=Image.open(path).size; scale=min(maxw/w,maxh/h)
    slide.shapes.add_picture(str(path),left,top,width=int(w*scale),height=int(h*scale))
for i,(title,body) in enumerate(slides):
 s=prs.slides.add_slide(prs.slide_layouts[6]); bg=s.background.fill; bg.solid(); bg.fore_color.rgb=RGBColor(15,31,47)
 box=s.shapes.add_textbox(Inches(.8), Inches(.7), Inches(11.8), Inches(1.1)); p=box.text_frame.paragraphs[0];p.text=title;p.font.size=Pt(32);p.font.bold=True;p.font.color.rgb=RGBColor(231,185,102)
 if i in figures:
  box=s.shapes.add_textbox(Inches(.8), Inches(2.0), Inches(5.1), Inches(4.4));box.text_frame.word_wrap=True;p=box.text_frame.paragraphs[0];p.text=body;p.font.size=Pt(19);p.font.color.rgb=RGBColor(246,244,239)
  add_fit(s,ROOT/'diagrammes'/'png'/figures[i],Inches(6.1),Inches(1.8),Inches(6.7),Inches(4.8))
 else:
  box=s.shapes.add_textbox(Inches(1), Inches(2.3), Inches(11.3), Inches(3.2));box.text_frame.word_wrap=True;p=box.text_frame.paragraphs[0];p.text=body;p.font.size=Pt(25);p.font.color.rgb=RGBColor(246,244,239)
 num=s.shapes.add_textbox(Inches(.8), Inches(6.9), Inches(11), Inches(.3));num.text_frame.text=f'{i+1:02d}   •   Soutenance 15 minutes'; num.text_frame.paragraphs[0].font.size=Pt(11);num.text_frame.paragraphs[0].font.color.rgb=RGBColor(180,190,198)
 speaker='Étudiant A' if i<8 else 'Étudiant B'
 duration='30 s' if i==0 or i>=13 else ('120 s' if i==12 else '60 s')
 s.notes_slide.notes_text_frame.text=f"Intervenant : {speaker}. Temps indicatif : {duration}.\n{body}\nSource : exécution locale enregistrée dans les fiches Q/C et ia/evaluation.json. Les limites du jeu synthétique sont explicitées à l’oral."
prs.save(OUT/'soutenance.pptx')
