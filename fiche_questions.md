# Questions probables du jury

1. Pourquoi utiliser deux bases ? MongoDB sert les documents opérationnels; Neo4j facilite les parcours et proximités.
2. Pourquoi MongoDB comme source de vérité ? Les descriptions, photos et historiques sont des documents évolutifs.
3. Pourquoi imbriquer les photos ? Elles sont consultées avec leur objet parent.
4. Pourquoi référencer l'usager ? Le même compte est partagé par plusieurs déclarations.
5. À quoi sert un index ? À accélérer des filtres fréquents; il ajoute un coût d'écriture et de stockage.
6. Que mesure explain() ? Le plan et les statistiques d'exécution observés par le moteur.
7. Qu'est-ce qu'un COLLSCAN ? Un parcours des documents de la collection.
8. Qu'est-ce qu'un IXSCAN ? Un parcours d'index utilisé pour satisfaire une requête.
9. Pourquoi une contrainte d'unicité ? Pour empêcher les doublons sur les identifiants logiques.
10. Comment limiter les injections NoSQL ? Modèles stricts, validation des opérateurs et requêtes construites côté serveur.
11. Comment stocker les mots de passe ? Un hachage bcrypt salé; jamais le secret en clair.
12. Pourquoi un JWT ? Il transporte une identité signée et une expiration pour les requêtes authentifiées.
13. À quoi sert le journal d'audit ? À garder une trace des connexions et opérations sensibles.
14. Pourquoi un TTL sur les journaux ? Pour appliquer une durée de conservation bornée.
15. Pourquoi une transaction sur la restitution ? Pour mettre à jour ensemble les documents liés ou annuler l'opération.
16. Pourquoi MongoDB doit être en replica set ? Le moteur exige ce mode pour les transactions multi-documents.
17. Comment fonctionne le score texte ? Le prototype fourni mesure un recouvrement lexical; TF-IDF doit encore être intégré.
18. Quelle est la limite de la vision ? Aucun modèle visuel entraîné n'est embarqué et le repli courant est un vecteur nul.
19. Quel est le rôle de l'agent ? Examiner et confirmer humainement une suggestion avant restitution.
20. Les performances sont-elles démontrées ? Non dans cette préparation; il faut lancer les moteurs et consigner les sorties explain.
21. Comment passer à l'échelle ? Répliquer MongoDB, dimensionner les index et organiser les partitions selon les besoins mesurés.
22. Comment protéger la vie privée ? Masquer les données d'identité, limiter les rôles et borner la conservation des journaux.
23. Pourquoi trois sites ? Ils représentent le scénario campus défini dans le sujet.
24. Pourquoi générer des données déterministes ? Pour faciliter la répétition des scénarios et la comparaison des résultats.
25. Quelles améliorations restent prioritaires ? Authentification/autorisation réelle, transaction, tests, mesures et captures réelles.
