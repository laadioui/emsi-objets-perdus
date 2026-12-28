const d=db.getSiblingDB("objets_perdus"), U=id=>ObjectId(id.toString(16).padStart(24,"0"));
function q(n,besoin,fn){print(`\nQ${String(n).padStart(2,"0")} | ${besoin}`); printjson(fn());}
// Nettoyage des seuls identifiants temporaires pour que le script puisse etre relance.
d.lost_reports.deleteMany({_id:U(900)}); d.found_items.deleteMany({_id:{$in:[U(901),U(902),U(903)]}});
// Q01 | un usager declare une perte | CU-01
q(1,"creer une declaration",()=>d.lost_reports.insertOne({_id:U(900),declarantId:U(7),description:{titre:"Cle USB",texte:"cle usb noire",categorie:"electronique",couleur:"noir",marque:"SanDisk"},datePerte:ISODate("2026-12-05"),statut:"ouverte",lieuPerte:{site:"Faculte des sciences",lieu:"Hall A"},photos:[],historiqueStatut:[]}));
// Q02 | un agent enregistre plusieurs objets | CU-02
q(2,"inserer un lot",()=>d.found_items.insertMany([1,2,3].map(i=>({_id:U(900+i),trouvePar:U(3),description:{titre:`Objet lot ${i}`,texte:"objet trouve",categorie:"accessoire",couleur:"gris",marque:"Inconnue"},dateTrouve:ISODate("2026-12-06"),statut:"en_stock",lieuTrouve:{site:"Bibliotheque centrale",lieu:"Accueil"},photos:[],historiqueStatut:[]}))));
// Q03 | corriger la description | CU-01
q(3,"corriger description",()=>d.lost_reports.updateOne({_id:U(900)},{$set:{"description.texte":"cle USB noire avec porte-cle"}}));
// Q04 | marquer les propositions d'un lot | CU-03
q(4,"mise a jour groupee",()=>d.matches.updateMany({scoreGlobal:{$gte:.7},statut:"proposee"},{$set:{statut:"confirmee"}}));
// Q05 | supprimer un doublon | CU-01
q(5,"supprimer doublon",()=>d.lost_reports.deleteOne({_id:U(900)}));
// Q06 | stock par categorie, date et sites | CU-04
q(6,"rechercher le stock",()=>d.found_items.find({$and:[{statut:"en_stock"},{dateTrouve:{$gte:ISODate("2026-10-01")}},{"lieuTrouve.site":{$in:["Faculte des sciences","Bibliotheque centrale"]}}]}).sort({dateTrouve:-1}).limit(10).toArray());
// Q07 | ouvert avec couleur ou marque | CU-01
q(7,"declarations couleur ou marque",()=>d.lost_reports.find({statut:"ouverte",$or:[{"description.couleur":/noir/i},{"description.marque":/apple/i}]}).sort({datePerte:-1}).toArray());
// Q08 | texte cles noires | CU-04
q(8,"recherche plein texte",()=>d.found_items.find({$text:{$search:"cles noires"}},{score:{$meta:"textScore"}}).sort({score:{$meta:"textScore"}}).limit(10).toArray());
// Q09 | dix dernieres pertes d'un usager | CU-01
q(9,"dernieres declarations",()=>d.lost_reports.find({declarantId:U(7)}).sort({datePerte:-1}).limit(10).toArray());
// Q10 | hash photo connu | CU-04
q(10,"photo par hash",()=>d.found_items.find({photos:{$elemMatch:{hash:"hash-1"}}}).toArray());
// Q11 | historique reserve apres date | CU-04
q(11,"historique reserve",()=>d.found_items.find({historiqueStatut:{$elemMatch:{statut:"reserve",date:{$gte:ISODate("2026-10-01")}}}}).toArray());
// Q12 | ajouter entree historique | CU-01
q(12,"ajouter statut",()=>d.lost_reports.updateOne({_id:U(201)},{$push:{historiqueStatut:{statut:"appariee",date:ISODate("2026-12-01")}}}));
// Q13 | corriger entree historique | CU-01
q(13,"modifier statut historique",()=>d.lost_reports.updateOne({_id:U(201),historiqueStatut:{$elemMatch:{statut:"appariee"}}},{$set:{"historiqueStatut.$[h].statut":"ouverte"}},{arrayFilters:[{"h.statut":"appariee"}]}));
// Q14 | joindre perte et objet | CU-03
q(14,"correspondances avec objets",()=>d.matches.aggregate([{$lookup:{from:"lost_reports",localField:"lostReportId",foreignField:"_id",as:"perte"}},{$lookup:{from:"found_items",localField:"foundItemId",foreignField:"_id",as:"objet"}},{$limit:10}]).toArray());
// Q15 | restitutions avec match et agent | CU-04
q(15,"historique restitutions",()=>d.returns.aggregate([{$lookup:{from:"matches",localField:"matchId",foreignField:"_id",as:"match"}},{$unwind:"$match"},{$lookup:{from:"lost_reports",localField:"match.lostReportId",foreignField:"_id",as:"perte"}},{$unwind:"$perte"},{$lookup:{from:"found_items",localField:"match.foundItemId",foreignField:"_id",as:"objet"}},{$unwind:"$objet"},{$lookup:{from:"users",localField:"agentId",foreignField:"_id",as:"agent"}},{$unwind:"$agent"},{$lookup:{from:"users",localField:"perte.declarantId",foreignField:"_id",as:"usager"}},{$unwind:"$usager"},{$project:{"agent.passwordHash":0,"usager.passwordHash":0}},{$limit:10}]).toArray());
// Q16 | objets trouves par site et categorie | CU-05
q(16,"tableau mensuel",()=>d.found_items.aggregate([{$match:{dateTrouve:{$gte:ISODate("2026-12-01")}}},{$group:{_id:{site:"$lieuTrouve.site",categorie:"$description.categorie"},total:{$sum:1}}},{$sort:{total:-1}},{$project:{_id:0,site:"$_id.site",categorie:"$_id.categorie",total:1}}]).toArray());
// Q17 | taux de restitution par site | CU-05
q(17,"taux et delai moyen",()=>d.lost_reports.aggregate([{$lookup:{from:"matches",localField:"_id",foreignField:"lostReportId",as:"m"}},{$unwind:{path:"$m",preserveNullAndEmptyArrays:true}},{$lookup:{from:"returns",localField:"m._id",foreignField:"matchId",as:"r"}},{$unwind:{path:"$r",preserveNullAndEmptyArrays:true}},{$group:{_id:"$lieuPerte.site",declarations:{$sum:1},restitutions:{$sum:{$cond:[{$ne:[{$ifNull:["$r.date",null]},null]},1,0]}},delaiJours:{$avg:{$cond:[{$ne:[{$ifNull:["$r.date",null]},null]},{$dateDiff:{startDate:"$datePerte",endDate:"$r.date",unit:"day"}},null]}}}},{$project:{site:"$_id",_id:0,declarations:1,restitutions:1,tauxRestitution:{$cond:[{$gt:["$declarations",0]},{$divide:["$restitutions","$declarations"]},0]},delaiMoyenJours:"$delaiJours"}},{$sort:{tauxRestitution:-1}}]).toArray());
// Q18 | categories les plus perdues et couleurs | CU-05
q(18,"categories et couleurs",()=>d.lost_reports.aggregate([{$group:{_id:{categorie:"$description.categorie",couleur:"$description.couleur"},total:{$sum:1}}},{$sort:{total:-1}},{$limit:5}]).toArray());
// Q19 | explain stock sans puis avec index | CU-06
q(19,"explain stock",()=>{const c=d.found_items, spec={statut:1,"description.categorie":1,dateTrouve:-1};for(const name of ["statut_1_description.categorie_1_dateTrouve_-1","dateTrouve_1_lieuTrouve.site_1_description.categorie_1"]){try{c.dropIndex(name);}catch(e){}} const filtre={statut:"en_stock","description.categorie":"cles",dateTrouve:{$gte:ISODate("2026-10-01")}};const metric=e=>{let p=e.queryPlanner.winningPlan,s=[];function walk(x){if(!x)return;if(x.stage)s.push(x.stage);if(x.inputStage)walk(x.inputStage);if(x.inputStages)x.inputStages.forEach(walk);if(x.queryPlan)walk(x.queryPlan);}walk(p);return {stage:s.includes("COLLSCAN")?"COLLSCAN":s.includes("IXSCAN")?"IXSCAN":s[0],totalDocsExamined:e.executionStats.totalDocsExamined,nReturned:e.executionStats.nReturned,executionTimeMillis:e.executionStats.executionTimeMillis};};const a=metric(c.find(filtre).explain("executionStats"));c.createIndex(spec,{name:"perf_stock"});const b=metric(c.find(filtre).explain("executionStats"));c.dropIndex("perf_stock");c.createIndex(spec);c.createIndex({dateTrouve:1,"lieuTrouve.site":1,"description.categorie":1});return {avant:a,apres:b};});
// Q20 | explain email | CU-07
q(20,"explain email sans puis avec index",()=>{const c=d.users;try{c.dropIndex("email_1");}catch(e){} const metric=e=>{let s=[];function w(x){if(!x)return;if(x.stage)s.push(x.stage);if(x.inputStage)w(x.inputStage);if(x.inputStages)x.inputStages.forEach(w);if(x.queryPlan)w(x.queryPlan);}w(e.queryPlanner.winningPlan);return {stage:s.includes("COLLSCAN")?"COLLSCAN":s.includes("IXSCAN")?"IXSCAN":s[0],totalDocsExamined:e.executionStats.totalDocsExamined,nReturned:e.executionStats.nReturned,executionTimeMillis:e.executionStats.executionTimeMillis};};const a=metric(c.find({email:"personne7@campus.example.com"}).explain("executionStats"));c.createIndex({email:1},{unique:true});const b=metric(c.find({email:"personne7@campus.example.com"}).explain("executionStats"));c.dropIndex("email_1");c.createIndex({email:1},{unique:true});return {avant:a,apres:b};});
// Q21 | explain audit utilisateur | CU-07
q(21,"explain audit sans puis avec index",()=>{const c=d.audit_logs;try{c.dropIndex("userId_1_horodatage_-1");}catch(e){} const filtre={userId:U(7)}, metric=e=>{let s=[];function w(x){if(!x)return;if(x.stage)s.push(x.stage);if(x.inputStage)w(x.inputStage);if(x.inputStages)x.inputStages.forEach(w);if(x.queryPlan)w(x.queryPlan);}w(e.queryPlanner.winningPlan);return {stage:s.includes("COLLSCAN")?"COLLSCAN":s.includes("IXSCAN")?"IXSCAN":s[0],totalDocsExamined:e.executionStats.totalDocsExamined,nReturned:e.executionStats.nReturned,executionTimeMillis:e.executionStats.executionTimeMillis};};const a=metric(c.find(filtre).sort({horodatage:-1}).hint({$natural:1}).explain("executionStats"));c.createIndex({userId:1,horodatage:-1});const b=metric(c.find(filtre).sort({horodatage:-1}).explain("executionStats"));c.dropIndex("userId_1_horodatage_-1");c.createIndex({userId:1,horodatage:-1});return {avant:a,apres:b};});
// Q22 | echecs de connexion | CU-07
q(22,"echecs sur 24h",()=>d.audit_logs.aggregate([{$match:{horodatage:{$gte:ISODate("2026-12-10T00:00:00Z"),$lt:ISODate("2026-12-11T00:00:00Z")}}},{$group:{_id:"$userId",echecs:{$sum:{$cond:[{$eq:["$action","connexion_echec"]},1,0]}},tentatives:{$sum:{$cond:[{$in:["$action",["connexion_echec","connexion_reussie"]]},1,0]}}}},{$match:{echecs:{$gt:0}}},{$sort:{echecs:-1}}]).toArray());
// Q23 | activite des agents | CU-07
q(23,"actions par agent",()=>d.audit_logs.aggregate([{$lookup:{from:"users",localField:"userId",foreignField:"_id",as:"u"}},{$unwind:"$u"},{$match:{"u.role":"agent", "u.actif":true}},{$group:{_id:"$u.prenom",actions:{$sum:1}}}]).toArray());
// Q24 | utilisateur le plus actif | CU-07
q(24,"journal groupe",()=>d.audit_logs.aggregate([{$group:{_id:"$userId",evenements:{$sum:1}}},{$sort:{evenements:-1}},{$limit:5}]).toArray());
// Q25 | photos associees aux objets en stock | CU-04
q(25,"photos en stock",()=>d.found_items.aggregate([{$match:{statut:"en_stock"}},{$unwind:"$photos"},{$project:{titre:"$description.titre",hash:"$photos.hash",categorie:"$description.categorie"}},{$limit:10}]).toArray());
