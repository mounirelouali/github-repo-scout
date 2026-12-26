# Grille d'évaluation documentée

Le but n'est pas de forcer une note numérique mais de décider. Fixer la grille avant la recherche; les poids ci-dessous sont une **proposition**, modifiable selon le besoin (ex. installation Windows stricte, budget zéro, sécurité, performance). Elle totalise 100.

| Critère | Poids | Évidence attendue |
|---|---:|---|
| Pertinence fonctionnelle | 35 | exigences vérifiées, sortie réellement exploitable, profondeur, limites |
| Qualité des preuves / validation | 20 | code, tests, benchmarks reproductibles et indépendants, test de cas réel |
| Compatibilité et déploiement | 15 | OS, stack, IDE, matériel, documentation, prérequis, maintenance de l'installation |
| Maturité et maintenance | 15 | création et ancienneté, derniers commits techniques, activité 30/90 j, continuité, releases, risques |
| Coût total et ressources | 10 | licence/coût d'usage, crédits/API, local/cloud, matériel, temps, options de contrôle |
| Adoption communautaire | 5 | étoiles/forks, contributions, réactivité, usage déclaré vérifié |

Critères bloquants: exigences obligatoires, licence/droits, budget maximal, OS/matériel strict, confidentialité, compatibilité, sécurité selon le contexte. Statut `pass`, `fail`, `unknown`. Un échec exclut; une inconnue critique bloque un verdict définitif. Un candidat archivé peut être pertinent pour un usage ponctuel, mais annoncer le risque.

### Qualité et activité
- Comparer sur une même date UTC et branche par défaut. Les fenêtres sont glissantes de 30 / 90 jours, pas des mois civils. Reporter le nombre de jours actifs aussi. Préciser si l'on a plafonné la pagination; dans ce cas seulement borne inférieure. Un repo récemment lancé avec des commits groupés n'est pas nécessairement solidement maintenu.
- Distinguer dates de création du dépôt, première publication publique (si connue), première preuve historique, dernier push, dernier commit de branche, derniers changements techniques et release. Une modification de README/licence ou le nombre d'étoiles ne prouve pas une correction technique.
- Stars/forks restent un indicateur secondaire, non une mesure de précision. 0 étoile n'implique pas que le code échoue; 20 000 étoiles ne prouvent pas qu'il traite le bon problème.
- Les benchmarks déclarés par l'auteur sont utiles s'ils détaillent données, métriques, machine et limites; ne pas les présenter comme validation indépendante. Pour un score de précision, vérifier la variable réellement mesurée.
- Avec des outils concurrents, connaître leur **mission**: vidéo de production vs extraction fonctionnelle vs spécification ne sont pas la même chose.

### Notation optionnelle
0 = absent/inadapté démontré; 1 = très faible; 2 = partiel; 3 = adéquat; 4 = solide; 5 = excellent sur ce critère et sur le cas. `null` = inconnu. Joindre des preuves et explication par score, y compris les zéros; ne pas attribuer automatiquement une note à partir du nombre de commits. Les notes ne sont pas des pourcentages de précision.

Le calcul donne un intervalle: borne basse = somme des notes connues pondérées; borne haute = borne basse + poids inconnus. Couverture = somme des poids des notes connues. Comparer les intervalles (un chevauchement n'autorise pas une certitude), afficher séparément les gates. Rapporter le gagnant proposé et la confiance, pas un faux score définitif. Pour tester la sensibilité, choisir une autre pondération explicitement annoncée et recalculer tous les mêmes critères avec les mêmes preuves. `scripts/score.py` effectue ce calcul sans réseau.

### Coûts
Estimation seulement si paramètres connus: (appels × coût/ appel) ou (tokens entrée × tarif entrée + tokens sortie × tarif sortie) avec unités et date, plus images/vidéo/outils selon le fournisseur. Les jetons et quotas d'abonnement ne sont pas les mêmes qu'un prix API. Préciser ce qui est gratuit localement, mais consomme CPU/GPU, RAM, disque, énergie et temps. Si aucun prix officiel ni mesure, écrire « non mesuré »; éviter les niveaux qualitatifs non étayés. Pour l'analyse vidéo: compter frames décodées, retenues, OCR local et images réellement envoyées au modèle séparément.
