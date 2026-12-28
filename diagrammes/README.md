# Diagrammes

Les treize diagrammes Mermaid de `src/*.mmd` sont rendus par Mermaid CLI en PNG dans `png/`. Les fichiers DOT des cas d’utilisation globaux et du graphe Neo4j sont conservés comme sources alternatives importables dans Graphviz. Les PNG 02 et 09 ont été rendus à partir des sources Mermaid équivalentes.

Les diagrammes reflètent les routes de `api/main.py`, les schémas des scripts et le flux IA de `ia/matching.py`. L’allocation A (MongoDB) / B (Neo4j et IA) reprend la répartition demandée dans le prompt; les membres restent des champs à compléter et cette répartition n’est pas une mesure indépendante du temps de travail de chacun. Les dates représentent les travaux observés dans le dépôt le 11 décembre 2026.

Le nouveau diagramme 13 détaille les modules usager, agent, administration et rapprochement. Les quatre cas d’utilisation sont décrits dans `cas_utilisation_detaillees.md`.
