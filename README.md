# Repo Scout

**Trouver le dépôt GitHub le plus pertinent pour un besoin en langage naturel — preuves à l'appui, sans suivre aveuglément les étoiles.**

Repo Scout est un **Agent Skill portable** et un plugin Claude Code. Il guide un agent de recherche/codage, avec ou sans scripts, depuis la demande initiale jusqu'au verdict et au protocole de validation. Il n'est ni un moteur de recherche payant ni un serveur MCP autonome : il s'appuie sur les capacités GitHub/web de l'agent et, facultativement, sur l'API GitHub en lecture seule.

<p align="center">
  <img src="assets/infographie-minimal.png" alt="Méthode Repo Scout en quatre chapitres : cerner le besoin, rechercher et vérifier, comparer sans biais, tester et recommander." width="680">
</p>

## À quoi sert-il ?

- « Trouve-moi le meilleur dépôt pour comprendre les fonctionnalités d'une application présentée dans une vidéo YouTube. »
- « Je veux un framework de jeu gratuit compatible Windows et VS Code. »
- « Trouve un outil de génération de documentation d'API qui marche hors ligne. »
- « Compare ces trois repositories n8n, en vérifiant les mises à jour et les coûts. »
- « Cherche une alternative à cet outil, compatible avec mon stack et mon budget. »

Le domaine n'est pas prédéfini. Le besoin, les contraintes, les critères et les poids s'adaptent à chaque demande. Le plugin **ne fait pas l'objet d'une dépendance à un modèle spécifique**. Il ne garantit pas une supériorité sans test et ne doit pas suivre automatiquement une suggestion de l'utilisateur.

## Comment ça marche ?

1. **Cadrer** : objectif concret, livrable, contraintes et grille annoncée.
2. **Découvrir** : rechercher plusieurs approches, alternatives récentes et spécialisées, comparer des outils ayant la même finalité.
3. **Vérifier** : ouvrir les dépôts, lire le code et sources ; dates, fréquence réelle des mises à jour (30/90 jours et jours actifs), releases, étoiles, forks, tests, licence, compatibilité, coûts.
4. **Comparer et tester** : preuves horodatées, contraintes bloquantes, notes pondérées facultatives, incertitudes, test reproductible sur le cas réel si autorisé.
5. **Recommander** : meilleur candidat ou gagnant validé, limites, alternative, procédure d'installation officielle, test d'acceptation.

### Critères par défaut (adaptables avant la recherche)

| Critère | Poids |
|---|---:|
| Pertinence fonctionnelle | 35 % |
| Qualité des preuves / validation | 20 % |
| Compatibilité / déploiement | 15 % |
| Maturité et maintenance | 15 % |
| Coût total et ressources | 10 % |
| Adoption communautaire | 5 % |

Critères bloquants définis à part. Les pondérations sont des choix méthodologiques, pas des résultats mesurés. Les valeurs inconnues restent inconnues; le calculateur fournit un intervalle de score et sa couverture, pas une certitude artificielle.

**Dates** : création du dépôt, première publication publique (si connue), dernier push, dernier commit de la branche, dernière mise à jour technique et release sont des informations différentes. Une date de création GitHub ne prouve pas une date de mise en ligne. L'activité est mesurée sur la branche et période indiquées, avec pagination et bornes inférieures signalées.

**Budget** : identification du véritable coût (local, API, abonnement/crédits du modèle, infra, ressources et temps) et des limites, sans chiffres inventés. Le collecteur GitHub n'appelle aucun modèle IA, mais la recherche et la synthèse par ton agent consomment son quota habituel.

## Installation

Ce dépôt est privé : l'agent ou la CLI doit être autorisé à le lire.

### ChatGPT

[Ouvrir Repo Scout dans ChatGPT](https://chatgpt.com/plugins/plugins_6b2f9b8be23481918c4466c6e1ca908a) (plugin privé personnel). Sélectionner le plugin puis décrire le besoin en langage naturel. Le manifeste portable `plugin.json` et le manifeste de compatibilité `.codex-plugin/plugin.json` accompagnent le skill sur GitHub.

### Claude Code — VS Code ou terminal

Dans une session Claude Code :

```text
/plugin marketplace add mounirelouali/github-repo-scout
/plugin install repo-scout@repo-scout-marketplace
```

Redémarrer la session si le skill n'apparaît pas. Puis :

```text
/repo-scout:repo-scout Trouve le repository GitHub le plus pertinent pour [mon besoin précis].
```

Ou simplement demander en langage naturel de rechercher, comparer et recommander un dépôt en utilisant Repo Scout.

Si l'accès au marketplace privé échoue, cloner le dépôt avec un compte GitHub autorisé et copier le dossier entier `skills/repo-scout` dans `.claude/skills/repo-scout` (projet) ou `~/.claude/skills/repo-scout` (utilisateur). Ne copie pas seulement le Markdown: les références et scripts font partie du skill.

### Codex, OpenCode, autres agents

Le format Agent Skill (`SKILL.md` + références + scripts) est indépendant du marketplace Claude. Pour Codex, copier `skills/repo-scout` dans `.agents/skills/repo-scout` du projet ou `~/.agents/skills/repo-scout` ; lancer une nouvelle session. Pour OpenCode ou les autres outils, utiliser leur mécanisme de découverte d'Agent Skills s'il est disponible, ou la procédure manuelle ci-dessous. Les intégrations spécifiques autres que Claude/Codex ne sont pas garanties.

### N'importe quel assistant ayant accès à GitHub

Donne-lui simplement ce prompt et ton besoin :

> Lis https://github.com/mounirelouali/github-repo-scout/blob/main/skills/repo-scout/SKILL.md et ses références. Utilise Repo Scout intégralement pour rechercher, vérifier et comparer les repositories GitHub répondant à ma demande suivante. Explique les preuves, dates, incertitudes et donne une recommandation exploitable. Mon besoin : [décrire ici].

Aucun besoin de copier des secrets dans le chat. Si l'agent ne peut pas accéder au dépôt privé ou au GitHub public, connecte le compte via son mécanisme autorisé ou clone localement; il ne doit pas inventer les statistiques.

## Collecte et calcul facultatifs

Python 3.10+ standard, aucun package externe. Depuis le dépôt :

```bash
python skills/repo-scout/scripts/github_research.py search --query "video demo specification" --query "screen recording workflow agent"
python skills/repo-scout/scripts/github_research.py audit vjanma/video-to-spec JuneYaooo/rea-video --max-pages 5 --inspect 3
python skills/repo-scout/scripts/score.py skills/repo-scout/references/example-scores.json
python -m unittest discover -s tests -v
```

Le collecteur appelle GitHub REST en lecture seule; il distingue aussi le plus ancien commit visible et la plus ancienne release visible lorsque la pagination permet de les relever. Il utilise `GITHUB_TOKEN` ou `GH_TOKEN` de l'environnement s'ils sont déjà configurés (ne jamais fournir le token dans la commande ou le rapport); fonctionne également sans token dans la limite des accès publics et quotas API. En cas de restriction réseau, l'agent peut utiliser un connecteur GitHub ou une recherche de sources officielles. La date de première publication, le code, la licence complète, les coûts et les performances exigent encore une vérification par l'agent. Le collecteur n'installe ni n'exécute les projets recherchés et ne note pas automatiquement la pertinence.

## Contenu

- [Skill principal](skills/repo-scout/SKILL.md) — instructions et garde-fous.
- [Grille d'évaluation](skills/repo-scout/references/evaluation.md) — critères, définition des mesures et scoring.
- [Protocole de benchmark](skills/repo-scout/references/benchmark.md) — comparabilité, cas réel, tests.
- [Gabarit du rapport](skills/repo-scout/references/report-template.md) — sortie vérifiable.
- [Exemple de score fictif](skills/repo-scout/references/example-scores.json) — illustration, pas un verdict.
- [Collecteur GitHub REST](skills/repo-scout/scripts/github_research.py) — métadonnées et historique avec limites.
- [Calculateur](skills/repo-scout/scripts/score.py) — intervalle, couverture et gates.
- [Cas de validation et scénarios de régression](examples/validation.md) — collecte réelle et tests d'acceptation à réaliser dans l'agent.
- [Tests automatisés](tests/test_repo_scout.py) — activité, déduplication, dates distinctes, inconnues, restrictions et scoring.
- [Infographie MINIMAL](assets/infographie-minimal.png).

## Validation et limites

Version initiale 1.0.0. Les 17 tests unitaires passent. Un audit réel de quatre dépôts (Watchreel, Video-to-Spec, SOPify et Rea-video) a également réussi (voir l'exemple). Les tests unitaires simulent les réponses REST pour vérifier la logique sans appeler GitHub; l'installation Claude Code et l'activation dans les autres agents doivent être validées sur la machine cible. Les recherches réelles dépendent du réseau, des permissions, des quotas GitHub et de la capacité de l'agent à vérifier les sources. Repo Scout ne garantit pas que son premier candidat est le meilleur du monde, ni un taux de réussite; il impose de documenter et tester les conclusions. Ne pas exécuter des repositories inconnus sans accord.

Documentation de référence : [Claude Code – plugins](https://code.claude.com/docs/en/plugins/install), [Claude Code – skills](https://code.claude.com/docs/en/skills), [OpenAI – Agent Skills](https://developers.openai.com/plugins/build/skills), [GitHub REST API](https://docs.github.com/en/rest).
