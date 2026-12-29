"""Initialise Metabase 0.65.4.3 sans dépendance Python externe."""

import json
import os
import time
import urllib.error
import urllib.request

BASE_URL = os.getenv("METABASE_URL", "http://metabase:3000").rstrip("/")
ADMIN_EMAIL = os.environ["METABASE_ADMIN_EMAIL"]
ADMIN_PASSWORD = os.environ["METABASE_ADMIN_PASSWORD"]
POSTGRES_PASSWORD = os.environ["POSTGRES_PASSWORD"]
DASHBOARD_NAME = "Vols NYC 2013 — Analyse des retards"
DATABASE_NAME = "Entrepôt Vols NYC"


def request(method, path, body=None, session=None, timeout=180):
    headers = {"Content-Type": "application/json"}
    if session:
        headers["X-Metabase-Session"] = session
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        BASE_URL + path,
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:2500]
        raise RuntimeError(f"Metabase {method} {path}: HTTP {exc.code}: {detail}") from exc
    return json.loads(raw) if raw.strip() else {}


def wait_for_metabase():
    for attempt in range(1, 121):
        try:
            properties = request("GET", "/api/session/properties", timeout=10)
            if properties.get("version"):
                print("Metabase est prêt.", flush=True)
                return properties
        except (OSError, RuntimeError, ValueError):
            pass
        if attempt % 6 == 0:
            print(f"Attente de Metabase: {attempt * 5} s...", flush=True)
        time.sleep(5)
    raise TimeoutError("Metabase n'a pas répondu dans le délai imparti.")


def open_session(properties):
    setup_token = properties.get("setup-token") or properties.get("setup_token")
    if setup_token:
        response = request(
            "POST",
            "/api/setup",
            {
                "token": setup_token,
                "user": {
                    "email": ADMIN_EMAIL,
                    "password": ADMIN_PASSWORD,
                    "first_name": "Correcteur",
                    "last_name": "Local",
                },
                "prefs": {
                    "site_name": "Entrepôt de données — Vols NYC",
                    "site_locale": "fr",
                },
            },
        )
        print("Compte administrateur Metabase créé.", flush=True)
        return response["id"]

    response = request(
        "POST",
        "/api/session",
        {"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    print("Connexion à l'instance Metabase existante réussie.", flush=True)
    return response["id"]


def ensure_database(session):
    databases = request("GET", "/api/database", session=session)
    items = databases.get("data", []) if isinstance(databases, dict) else databases
    for database in items:
        if database.get("name") == DATABASE_NAME:
            print(f"Connexion PostgreSQL réutilisée (id={database['id']}).", flush=True)
            return database["id"]

    database = request(
        "POST",
        "/api/database",
        {
            "name": DATABASE_NAME,
            "engine": "postgres",
            "details": {
                "host": os.getenv("POSTGRES_HOST", "postgres"),
                "port": 5432,
                "dbname": "entrepot",
                "user": "postgres",
                "password": POSTGRES_PASSWORD,
                "ssl": False,
            },
            "is_full_sync": True,
            "is_on_demand": False,
            "auto_run_queries": True,
        },
        session=session,
    )
    print(f"Connexion PostgreSQL créée (id={database['id']}).", flush=True)
    return database["id"]


def questions(database_id):
    definitions = [
        {
            "name": "Vols par mois",
            "description": "Évolution mensuelle du nombre de vols au départ de New York en 2013.",
            "display": "line",
            "sql": """
                SELECT DATE_TRUNC('month', d.full_date)::date AS mois,
                       COUNT(*) AS nombre_vols
                FROM dbt_marts.fct_flights AS f
                JOIN dbt_marts.dim_date AS d ON d.date_key = f.date_key
                GROUP BY DATE_TRUNC('month', d.full_date)::date
                ORDER BY mois
            """,
            "visualization_settings": {
                "graph.dimensions": ["mois"],
                "graph.metrics": ["nombre_vols"],
                "graph.x_axis.title_text": "Mois",
                "graph.y_axis.title_text": "Nombre de vols",
            },
        },
        {
            "name": "Retard moyen au départ par compagnie",
            "description": "Retard moyen en minutes, exprimé par code IATA pour conserver un axe lisible.",
            "display": "bar",
            "sql": """
                SELECT a.carrier_code AS compagnie,
                       ROUND(AVG(f.departure_delay_min), 2) AS retard_moyen_min
                FROM dbt_marts.fct_flights AS f
                JOIN dbt_marts.dim_airline AS a ON a.carrier_code = f.carrier_code
                WHERE f.departure_delay_min IS NOT NULL
                GROUP BY a.carrier_code
                ORDER BY retard_moyen_min DESC
            """,
            "visualization_settings": {
                "graph.dimensions": ["compagnie"],
                "graph.metrics": ["retard_moyen_min"],
                "graph.x_axis.title_text": "Compagnie (code IATA)",
                "graph.y_axis.title_text": "Retard moyen au départ (minutes)",
            },
        },
        {
            "name": "Retard moyen selon l'âge de l'avion",
            "description": "Retard moyen par classe d'âge, limité aux avions de 0 à 60 ans pour éviter les valeurs aberrantes.",
            "display": "bar",
            "sql": """
                WITH vols_classes AS (
                    SELECT CASE
                               WHEN p.plane_age_years < 8 THEN '0-7 ans'
                               WHEN p.plane_age_years < 16 THEN '8-15 ans'
                               WHEN p.plane_age_years < 24 THEN '16-23 ans'
                               WHEN p.plane_age_years < 32 THEN '24-31 ans'
                               WHEN p.plane_age_years < 40 THEN '32-39 ans'
                               WHEN p.plane_age_years < 48 THEN '40-47 ans'
                               WHEN p.plane_age_years < 56 THEN '48-55 ans'
                               ELSE '56-60 ans'
                           END AS classe_age,
                           CASE
                               WHEN p.plane_age_years < 8 THEN 1
                               WHEN p.plane_age_years < 16 THEN 2
                               WHEN p.plane_age_years < 24 THEN 3
                               WHEN p.plane_age_years < 32 THEN 4
                               WHEN p.plane_age_years < 40 THEN 5
                               WHEN p.plane_age_years < 48 THEN 6
                               WHEN p.plane_age_years < 56 THEN 7
                               ELSE 8
                           END AS ordre,
                           f.departure_delay_min
                    FROM dbt_marts.fct_flights AS f
                    JOIN dbt_marts.dim_plane AS p ON p.tailnum = f.tailnum
                    WHERE f.departure_delay_min IS NOT NULL
                      AND p.plane_age_years BETWEEN 0 AND 60
                )
                SELECT classe_age,
                       ROUND(AVG(departure_delay_min), 2) AS retard_moyen_min,
                       COUNT(*) AS nombre_vols
                FROM vols_classes
                GROUP BY classe_age, ordre
                ORDER BY ordre
            """,
            "visualization_settings": {
                "graph.dimensions": ["classe_age"],
                "graph.metrics": ["retard_moyen_min"],
                "graph.x_axis.title_text": "Classe d'âge de l'avion",
                "graph.y_axis.title_text": "Retard moyen au départ (minutes)",
            },
        },
        {
            "name": "Top 10 destinations",
            "description": "Les dix aéroports de destination recevant le plus de vols depuis New York.",
            "display": "table",
            "sql": """
                SELECT a.airport_name AS destination,
                       COUNT(*) AS nombre_vols
                FROM dbt_marts.fct_flights AS f
                JOIN dbt_marts.dim_airport AS a ON a.airport_code = f.dest_airport_code
                GROUP BY a.airport_name
                ORDER BY nombre_vols DESC
                LIMIT 10
            """,
            "visualization_settings": {},
        },
    ]

    for definition in definitions:
        definition["dataset_query"] = {
            "type": "native",
            "native": {"query": definition.pop("sql").strip(), "template-tags": {}},
            "database": database_id,
        }
        definition["type"] = "question"
        definition["collection_id"] = None
    return definitions


def upsert_cards(session, definitions):
    existing = request("GET", "/api/card", session=session)
    by_name = {card.get("name"): card for card in existing}
    cards = []
    for definition in definitions:
        name = definition["name"]
        if name in by_name:
            card_id = by_name[name]["id"]
            update = dict(definition)
            update.pop("collection_id", None)
            update["archived"] = False
            request("PUT", f"/api/card/{card_id}", update, session=session)
            print(f"Carte mise à jour: {name}", flush=True)
        else:
            card = request("POST", "/api/card", definition, session=session)
            card_id = card["id"]
            print(f"Carte créée: {name}", flush=True)
        cards.append({"id": card_id, "name": name})
    return cards


def ensure_dashboard(session, cards):
    dashboards = request("GET", "/api/dashboard", session=session)
    dashboard = next((d for d in dashboards if d.get("name") == DASHBOARD_NAME), None)
    if dashboard is None:
        dashboard = request(
            "POST",
            "/api/dashboard",
            {
                "name": DASHBOARD_NAME,
                "description": "Tableau de bord reproductible créé automatiquement à partir des modèles dbt.",
                "parameters": [],
            },
            session=session,
        )
        print(f"Dashboard créé (id={dashboard['id']}).", flush=True)
    else:
        print(f"Dashboard réutilisé (id={dashboard['id']}).", flush=True)

    layout = [
        {"row": 0, "col": 0},
        {"row": 0, "col": 12},
        {"row": 8, "col": 0},
        {"row": 8, "col": 12},
    ]
    dashcards = []
    for index, (card, position) in enumerate(zip(cards, layout), start=1):
        dashcards.append(
            {
                "id": -index,
                "card_id": card["id"],
                "row": position["row"],
                "col": position["col"],
                "size_x": 12,
                "size_y": 8,
                "parameter_mappings": [],
                "visualization_settings": {},
                "series": [],
            }
        )
    request(
        "PUT",
        f"/api/dashboard/{dashboard['id']}",
        {"dashcards": dashcards},
        session=session,
    )
    return dashboard["id"]


def validate_cards(session, cards):
    for card in cards:
        result = request("POST", f"/api/card/{card['id']}/query", {}, session=session)
        rows = result.get("data", {}).get("rows", [])
        if not rows:
            raise RuntimeError(f"La requête de la carte '{card['name']}' ne retourne aucune ligne.")
        print(f"Requête validée: {card['name']} ({len(rows)} lignes).", flush=True)


def main():
    properties = wait_for_metabase()
    session = open_session(properties)
    database_id = ensure_database(session)
    cards = upsert_cards(session, questions(database_id))
    dashboard_id = ensure_dashboard(session, cards)
    validate_cards(session, cards)
    print("AUTOMATISATION_METABASE_OK", flush=True)
    print(f"DASHBOARD_ID={dashboard_id}", flush=True)
    print(f"URL_INTERNE={BASE_URL}/dashboard/{dashboard_id}", flush=True)


if __name__ == "__main__":
    main()
