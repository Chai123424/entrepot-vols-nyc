# Entrepôt de données — Vols NYC 2013

Projet réalisé dans le cadre de l’examen pratique de M2 — **Sujet 3 : entrepôt de données et restitution**.

L’objectif est de transformer les vols au départ de New York en 2013 en un entrepôt PostgreSQL exploitable par des analystes. dbt Core construit le schéma en étoile et vérifie sa qualité. Metabase restitue les résultats dans un tableau de bord consacré aux retards.

**Auteure : Chaimae Faiz**

## Démarrage rapide pour le correcteur — Windows

### Prérequis

- Windows avec PowerShell ;
- Git ;
- Docker Desktop démarré ;
- une connexion Internet pour le premier téléchargement des images.

Aucune installation locale de Python, PostgreSQL, dbt ou Metabase n’est nécessaire.

### Lancer le projet

```powershell
git clone https://github.com/Chai123424/entrepot-vols-nyc.git
cd entrepot-vols-nyc
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\demarrer_reproductible.ps1
```

Le paramètre `ExecutionPolicy` est limité à la fenêtre PowerShell en cours.

Le script :

1. génère des secrets locaux dans `.env.reproductible` ;
2. démarre PostgreSQL 16 et Metabase 0.65.4.3 ;
3. charge les quatre CSV avec PostgreSQL `COPY` ;
4. exécute les modèles dbt, les 20 tests et `dbt docs generate` ;
5. crée le compte Metabase, la connexion PostgreSQL, les quatre cartes et le dashboard ;
6. vérifie que les requêtes des cartes retournent des résultats ;
7. affiche l’adresse du dashboard et les identifiants locaux.

Le premier lancement comprend le téléchargement et la construction des images Docker. À la fin, ouvrir l’adresse affichée, par défaut :

```text
http://localhost:3000
```

Le compte initial utilise l’adresse `demo@vols-nyc.test`. Le mot de passe est généré aléatoirement et affiché dans le terminal. Il est aussi enregistré dans `.env.reproductible`, **fichier local ignoré par Git**.

### Relancer ou arrêter

Une nouvelle exécution du script recharge les données et met à jour les cartes sans créer de deuxième dashboard :

```powershell
.\demarrer_reproductible.ps1
```

Pour arrêter les conteneurs sans supprimer les volumes :

```powershell
docker compose --env-file .env.reproductible -f docker-compose.reproductible.yml down
```

Ne pas ajouter `-v` sauf si l’on souhaite volontairement supprimer les données de cet environnement.

## Architecture

```mermaid
flowchart LR
    CSV["4 CSV nycflights13"] --> COPY["PostgreSQL COPY"]
    COPY --> RAW["Schéma dbt_raw"]
    RAW --> STG["dbt : 4 vues de staging<br/>schéma dbt_staging"]
    STG --> MARTS["dbt : tables du schéma dbt_marts<br/>1 fait + 4 dimensions"]
    MARTS --> TESTS["20 tests dbt + documentation"]
    MARTS --> API["Script Python d’initialisation<br/>API Metabase"]
    API --> MB["Dashboard Metabase<br/>port local 3000"]
```

Les transformations restent réalisées par dbt. `COPY` remplace uniquement le chargement ligne par ligne des seeds dans l’environnement automatisé.

## Modèle en étoile

- **`fct_flights`** : une ligne par vol, soit 336 776 lignes ;
- **`dim_date`** : une ligne par jour ;
- **`dim_airline`** : une ligne par compagnie ;
- **`dim_airport`** : une ligne par aéroport, soit 1 462 références après complément ;
- **`dim_plane`** : une ligne par avion immatriculé.

Les modèles de staging harmonisent les noms et les types. Les tables de faits et dimensions sont matérialisées en tables pour les lectures analytiques.

### Correction du référentiel des aéroports

L’ajout du test de relation sur les destinations a révélé 7 602 vols vers quatre codes absents du fichier `airports.csv` initial : `SJU`, `BQN`, `STT` et `PSE`. Ces vols étaient écartés des jointures avec la dimension.

`dim_airport` ajoute maintenant ces quatre références, avec leurs noms et fuseaux horaires, mais laisse leurs coordonnées à `NULL` plutôt que d’inventer des valeurs. Aucun vol n’est supprimé. Le typage explicite de `stg_airports` garantit le même comportement avec `dbt seed` et avec `COPY`. La relation entre les destinations et la dimension est désormais validée par les 20 tests.

## Questions métier et résultats

1. **Comment le trafic évolue-t-il pendant l’année ?**  
   Le creux de février est visible avec 24 951 vols, tandis que l’activité est maximale pendant l’été.

2. **Quelles compagnies présentent les retards moyens les plus importants ?**  
   Frontier (`F9`) atteint environ 20,22 minutes et ExpressJet (`EV`) environ 19,96 minutes. Les codes IATA sont utilisés dans le graphique automatisé pour garder l’axe lisible.

3. **L’âge de l’avion semble-t-il lié au retard ?**  
   Les moyennes ne montrent pas de relation simple et monotone avec l’âge. La classe 8–15 ans obtient la moyenne la plus élevée, environ 14,16 minutes. Ce résultat ne constitue pas une preuve de causalité.

4. **Quelles sont les principales destinations ?**  
   Chicago O’Hare arrive en tête avec 17 283 vols, devant Atlanta avec 17 215 et Los Angeles avec 16 174.

## Optimisation et preuves mesurées

Sur l’environnement de test :

| Mesure | Résultat observé |
|---|---:|
| Premier chargement des quatre CSV avec `COPY` | 18,7 s |
| Chargement lors d’une relance | 2,1 s |
| Modèles dbt exécutés | 9 réussites, 0 erreur |
| Tests dbt après enrichissement | 20 réussites, 0 erreur |
| Dashboard après plusieurs relances | Un seul dashboard, sans doublon |

Ces temps sont des observations locales, pas une promesse de performance sur une autre machine. Le précédent chargement avec `dbt seed` prenait environ 21 minutes, ce qui justifie l’utilisation de `COPY` pour la reproduction.

Les journaux sont conservés dans :

- `preuves/06_automatisation_dbt.txt` ;
- `preuves/07_automatisation_metabase.txt` ;
- `preuves/08_conteneurs_reproductibles.txt` ;
- `preuves/10_dbt_test_20_PASS.txt`.

## Choix techniques

- **PostgreSQL `COPY` plutôt que `dbt seed` pour l’automatisation :** chargement beaucoup plus rapide sur ce volume. dbt conserve les transformations, les tests et la documentation.
- **API Metabase plutôt qu’un partage du volume local :** le dashboard est recréé sur une machine vierge sans exporter de compte ou de base interne.
- **Version Metabase épinglée :** l’API est utilisée avec la version 0.65.4.3 testée, au lieu de `latest`.
- **dbt dans Docker :** le correcteur n’a pas à gérer les versions de Python et des dépendances sur son poste.
- **Secrets externalisés :** `.env.reproductible` est ignoré par Git ; seul `.env.reproductible.example` est versionné.

## Limites connues

- Le lanceur automatique est actuellement fourni pour Windows/PowerShell.
- Le premier lancement dépend du réseau et du temps de téléchargement des images.
- L’instance Metabase est locale ; `localhost` n’est pas une adresse publique.
- Les données sont limitées à l’année 2013 et l’analyse de l’âge des avions reste descriptive.
- Les comptes et mots de passe de démonstration ne doivent pas être réutilisés sur un environnement exposé.

## Données

Jeu de données du package R `nycflights13`, récupéré au format CSV depuis :

https://github.com/vincentarelbundock/Rdatasets
