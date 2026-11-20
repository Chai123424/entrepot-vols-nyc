\# Entrepôt de données — Vols NYC 2013

Examen pratique (Master 2 — Sujet 3 : entrepôt de données et restitution).



J'ai pris les 336 776 vols au départ de New York en 2013, chargés dans PostgreSQL,

transformés en schéma en étoile avec dbt, puis visualisés dans un tableau de bord

Metabase pour analyser les retards. J'ai choisi ce dataset parce que la ponctualité

des vols est un vrai problème de fiabilité de système, ce qui colle avec mon Master.



\*\*Chaimae Faiz\*\*



\## Architecture



```mermaid

flowchart LR

&#x20;   CSV\["4 CSV\&lt;br/\&gt;(nycflights13)"] --\&gt;|"dbt seed"| RAW\["dbt\_raw\&lt;br/\&gt;PostgreSQL (Docker)"]

&#x20;   RAW --\&gt; STG\["dbt\_staging\&lt;br/\&gt;4 vues"]

&#x20;   STG --\&gt; MARTS\["dbt\_marts\&lt;br/\&gt;schéma en étoile :\&lt;br/\&gt;fct\_flights + 4 dimensions"]

&#x20;   MARTS --\&gt; MB\["Metabase (Docker)\&lt;br/\&gt;port 3000"]

```



Trois outils : PostgreSQL 16 et Metabase dans Docker, dbt Core pour

les transformations et les tests.



\## Prérequis



Docker Desktop , Python, Git. 



\## Installation



1\. Cloner le dépôt, puis `cd entrepot-projet`

2\. Copier `.env.example` en `.env` et y mettre un mot de passe PostgreSQL

&#x20;  (le `.env` n'est pas versionné, aucun secret dans le dépôt)

3\. `docker compose up -d`

4\. `pip install dbt-postgres`

5\. Créer `entrepot\_vols/profiles.yml` (ignoré par Git, il contient le mot de passe) :

&#x20;  ```yaml

&#x20;  entrepot\_vols:

&#x20;    target: dev

&#x20;    outputs:

&#x20;      dev:

&#x20;        type: postgres

&#x20;        host: localhost

&#x20;        port: 5432

&#x20;        user: postgres

&#x20;        password: \&lt;le mot de passe du .env\&gt;

&#x20;        dbname: entrepot

&#x20;        schema: dbt

&#x20;        threads: 4

&#x20;  ```



\## Lancement



```powershell

cd entrepot\_vols

dbt build

```



Cette commande charge les CSV, crée les vues et les tables du schéma en étoile,

et lance les 14 tests. Résultat attendu : `Done. PASS=27 WARN=0 ERROR=0`

(captures dans `preuves/`).



\*\*Attention, comptez \~21 minutes\*\* : `dbt seed` insère les 336 776 vols ligne par ligne.

C'est une limite connue de dbt, pas un bug — allez chercher un café.



\## Le tableau de bord



Metabase sur http://localhost:3000. Au premier lancement, créez un compte et ajoutez

la base : PostgreSQL, hôte entrepot\_db,

port `5432`, base `entrepot`, utilisateur `postgres`, mot de passe du `.env`.



Le dashboard « Vols NYC 2013 — Analyse des retards » répond à 4 questions :



1\. \*\*Vols par mois\*\* — creux en février, pic en juillet

2\. \*\*Retard par compagnie\*\* — de \~4 min (US Airways) à \~20 min (Frontier, ExpressJet)

3\. \*\*L'âge de l'avion joue-t-il ?\*\* — Non : retard stable (9-14 min) quel que soit l'âge.

&#x20;  Résultat négatif, mais c'est un résultat.

4\. \*\*Top destinations\*\* — Chicago, Atlanta, Los Angeles



\## Mes galères (pour de vrai)



\- Le seed de 21 minutes : j'ai cru que dbt était planté. Non, c'est juste lent.

\- Metabase qui « oubliait » mon compte : sa base interne était dans le conteneur.

&#x20; Corrigé avec le volume `metabase\_data` dans le `docker-compose.yml`.

\- Les CSV ont une première colonne sans nom (héritage de R), corrigée par

&#x20; `corriger\_en\_tetes.py` avant le seed.



\## Données



Package R `nycflights13`, en CSV via https://github.com/vincentarelbundock/Rdatasets

