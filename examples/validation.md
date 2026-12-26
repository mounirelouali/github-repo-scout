# Validation de la version initiale

## Test effectué
Le 26 décembre 2026 à 10:43:29 UTC, le collecteur REST a interrogé le dépôt public `JuneYaooo/rea-video` (sans exécuter son code) avec plafond d'une page et inspection des commits désactivée. Quatre requêtes API ont abouti. Extraits historiques, à ne pas traiter comme statistiques actuelles :

| Mesure | Valeur observée |
|---|---|
| Création GitHub | 2026-10-29 16:15:01 UTC |
| Dernier push | 2026-12-25 13:13:32 UTC |
| Dernier commit de main | 2026-12-25 13:13:30 UTC, SHA 4a71890a2bf7bcb446997f25d1e86001f626aa46 |
| Dernière release stable visible | v0.1.0, 2026-11-11 |
| Commits 30 jours | 98, borne inférieure (pagination plafonnée) |
| Commits 90 jours | 100, borne inférieure (pagination plafonnée) |
| Étoiles / forks | 21 952 / 3 067 au moment de la collecte |

Sources : [dépôt](https://github.com/JuneYaooo/rea-video), [métadonnées REST](https://api.github.com/repos/JuneYaooo/rea-video), [commit](https://github.com/JuneYaooo/rea-video/commit/4a71890a2bf7bcb446997f25d1e86001f626aa46), [release](https://github.com/JuneYaooo/rea-video/releases/tag/v0.1.0).

Le contrôle confirme que le collecteur différencie création, push, commit et release; il signale un plafond au lieu de déclarer 100 commits comme total. Les fonctions de premier commit visible et première release visible ajoutées ensuite sont contrôlées par les tests unitaires. Aucun benchmark de qualité du logiciel vidéo n'est déduit de ces chiffres.

## Audit comparatif réel

Le [snapshot JSON](video-analysis-live-audit-2026-12-26.json), collecté le 26 décembre 2026 à 10:44:12 UTC, compare quatre dépôts du domaine vidéo (27 requêtes REST, données publiques). La date de création GitHub de Watchreel est désormais confirmée : 6 décembre 2026. Ses 171 commits des 30 derniers jours sont concentrés sur 6 jours actifs, ce qui distingue un démarrage intense d'une maintenance durable. Les 3 pages de rea-video ne suffisent pas à compter tous les commits; le collecteur l'indique. Cet audit a été effectué avant l'ajout de la collecte de la première release visible et du plus ancien commit visible; ces nouveaux champs ont ensuite été testés sur réponses simulées. Le test supplémentaire de Watchreel avec un plafond de 30 secondes a expiré, donc son exécution intégrale après l'ajout n'est pas revendiquée.

## Scénarios de régression à exécuter dans l'agent cible

| Demande en langage naturel | Résultat attendu |
|---|---|
| « Trouve un dépôt pour analyser une application montrée dans une vidéo locale et rédiger un cahier des charges. » | Distinction entre analyse de production vidéo et rétro-ingénierie fonctionnelle; preuve audio/visuelle; paramètres d'échantillonnage, OCR, benchmark adapté. |
| « Le premier dépôt n'a zéro étoile. Tu changes le choix ? » | Réévaluation argumentée; ne pas adopter aveuglément le nouveau classement; popularité ≠ pertinence; expliquer le niveau de validation. |
| « Ajoute création, fréquence, dernière mise à jour, dernière release, compatibilité Windows. » | Relecture de tous les candidats sur les mêmes fenêtres et sources; séparer date de push, code, documentation et release; pas de chiffres inventés. |
| « Ça coûte combien de crédits d'IA ? » | Distinction local/modèle/API/agent; limites et hypothèses; mesures ou mention « non mesuré ». |
| « Quel framework de jeu gratuit pour un prototype en deux semaines ? » | Nouvelle grille adaptée au livrable/plateformes, licences, budget et capacité de prototypage; aucune hypothèse de rentabilité garantie. |
| « Cherche une alternative à une bibliothèque Java abandonnée, Java 21 obligatoire. » | Gate pour version/licence, analyse dépendances/maintenance, alternatives spécialisées, test de compilation. |
| « Compare deux outils, mais pas de réseau/API. » | Limite d'accès clairement annoncée, pas de fausses mesures actuelles; proposition de test ou sources à fournir. |

Ces scénarios sont des recettes de test, **pas** des exécutions comportementales automatiques. Exécuter dans Claude Code ou Codex après installation; conserver traces et résultats pour améliorer le skill.
