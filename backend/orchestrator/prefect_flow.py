import json
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List

from prefect import flow, get_run_logger, task
from prefect.task_runners import ConcurrentTaskRunner

from backend.services.supabase_service import get_supabase_client


# =====================
# TASK 1-4: PARALLEL EXTRACTION TASKS
# =====================

@task(name="Task 1: TMDB API Extraction", retries=2)
def extract_tmdb_metadata() -> List[Dict[str, Any]]:
    """
    Extrait les métadonnées des films depuis l'API TMDB.
    Task 1 du DAG - Exécution en parallèle.
    """
    logger = get_run_logger()
    logger.info("🎬 Tâche 1: Démarrage extraction TMDB...")

    try:
        # TODO: Intégrer requête réelle TMDB API
        # api_key = os.getenv("TMDB_API_KEY")
        # response = requests.get(f"https://api.themoviedb.org/3/discover/movie?...")
        
        result = [
            {
                "source": "tmdb",
                "title": "The Shining",
                "release_date": 1980,
                "description": "Un homme, sa femme et son fils vivent isolés l'hiver.",
            },
            {
                "source": "tmdb",
                "title": "It",
                "release_date": 1990,
                "description": "Un groupe d'enfants affronte une entité maléfique.",
            },
        ]
        logger.info(f"✓ TMDB: {len(result)} films extraits")
        return result
    except Exception as exc:
        logger.error(f"✗ Erreur TMDB: {exc}")
        return []


@task(name="Task 2: Rotten Tomatoes Scraping", retries=2)
def scrape_rotten_tomatoes() -> List[Dict[str, Any]]:
    """
    Web scrape les critiques et informations depuis Rotten Tomatoes.
    Task 2 du DAG - Exécution en parallèle.
    """
    logger = get_run_logger()
    logger.info("🍅 Tâche 2: Démarrage scraping Rotten Tomatoes...")

    try:
        # TODO: Intégrer scraping réel avec BeautifulSoup
        # url = "https://www.rottentomatoes.com/browse/movies_in_theaters"
        # response = requests.get(url)
        # soup = BeautifulSoup(response.text, "html.parser")
        
        result = [
            {
                "source": "rotten_tomatoes",
                "title": "The Shining",
                "critics_score": 95,
                "audience_score": 84,
            },
            {
                "source": "rotten_tomatoes",
                "title": "It",
                "critics_score": 87,
                "audience_score": 86,
            },
        ]
        logger.info(f"✓ RT: {len(result)} entrées scrappées")
        return result
    except Exception as exc:
        logger.error(f"✗ Erreur RT: {exc}")
        return []


@task(name="Task 3: Local Database Extraction", retries=2)
def extract_local_database() -> List[Dict[str, Any]]:
    """
    Extrait les données depuis la base de données locale.
    Task 3 du DAG - Exécution en parallèle.
    """
    logger = get_run_logger()
    logger.info("🗄️ Tâche 3: Extraction base locale...")

    try:
        # TODO: Intégrer requête réelle SQLite/PostgreSQL
        # conn = sqlite3.connect("database/horror_movies.db")
        # cursor = conn.cursor()
        # results = cursor.execute("SELECT * FROM movies").fetchall()
        
        result = [
            {
                "source": "local_db",
                "title": "The Ring",
                "director": "Gore Verbinski",
                "year": 2002,
            },
        ]
        logger.info(f"✓ Local DB: {len(result)} enregistrements")
        return result
    except Exception as exc:
        logger.error(f"✗ Erreur Local DB: {exc}")
        return []


@task(name="Task 4: External Data Source", retries=2)
def load_external_datasource() -> List[Dict[str, Any]]:
    """
    Charge les données depuis une source externe (CSV, API tierce, etc.).
    Task 4 du DAG - Exécution en parallèle.
    """
    logger = get_run_logger()
    logger.info("📊 Tâche 4: Chargement source externe...")

    try:
        # TODO: Intégrer chargement réel CSV/API
        # df = pd.read_csv("data/external_movies.csv")
        # results = df.to_dict(orient="records")
        
        result = [
            {
                "source": "external",
                "title": "Saw",
                "franchise": "Saw",
                "films_in_series": 10,
            },
        ]
        logger.info(f"✓ External: {len(result)} sources chargées")
        return result
    except Exception as exc:
        logger.error(f"✗ Erreur External: {exc}")
        return []


# =====================
# TASK 5: SPARK TEXT PROCESSING
# =====================

@task(name="Task 5: Spark Text Processing", timeout_seconds=300)
def spark_text_processing() -> Dict[str, Any]:
    """
    Exécute un spark-submit pour le traitement à grande échelle.
    Task 5 du DAG - Traitement des gros volumes textuels.
    """
    logger = get_run_logger()
    logger.info("⚡ Tâche 5: Lancement Spark text processing...")

    script_path = Path(__file__).parent / "spark_text_processing.py"

    try:
        # Essayer spark-submit en premier
        command = ["spark-submit", str(script_path)]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            timeout=300,
        )
        result = json.loads(completed.stdout.strip() or "{}")
        logger.info("✓ Spark processing réussi")
        return result
    except FileNotFoundError:
        logger.warning("spark-submit non trouvé, exécution locale...")
        try:
            completed = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                check=True,
                timeout=300,
            )
            result = json.loads(completed.stdout.strip() or "{}")
            logger.info("✓ Spark processing (local) réussi")
            return result
        except Exception as exc:
            logger.error(f"✗ Erreur Spark: {exc}")
            return {"error": "spark_processing_failed", "detail": str(exc)}


# =====================
# TASK 6: FUZZY RECONCILIATION (Dépendance)
# =====================

def _fuzzy_ratio(source: str, target: str) -> float:
    """Calcule le ratio de similarité entre deux chaînes."""
    return SequenceMatcher(None, source.lower(), target.lower()).ratio()


@task(name="Task 6: Fuzzy Matching Reconciliation")
def reconcile_data(
    tmdb_data: List[Dict[str, Any]],
    rotten_data: List[Dict[str, Any]],
    local_data: List[Dict[str, Any]],
    external_data: List[Dict[str, Any]],
    spark_result: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Réconcilie et fusionne les données de toutes les sources.
    Task 6 du DAG - Dépend de toutes les tâches précédentes.
    """
    logger = get_run_logger()
    logger.info("🔗 Tâche 6: Réconciliation fuzzy matching...")

    all_records = tmdb_data + rotten_data + local_data + external_data
    fused: Dict[str, Dict[str, Any]] = {}

    for record in all_records:
        normalized_title = record.get("title", "").strip().lower()
        if not normalized_title:
            continue

        matched_key = None
        best_ratio = 0

        # Trouver la meilleure correspondance
        for existing_title in fused:
            ratio = _fuzzy_ratio(existing_title, normalized_title)
            if ratio > 0.80 and ratio > best_ratio:
                matched_key = existing_title
                best_ratio = ratio

        if matched_key is None:
            # Nouvelle entrée
            fused[normalized_title] = {
                "title": record.get("title", "Unknown"),
                "data": {k: v for k, v in record.items() if k not in ["title", "source"]},
                "sources": [record.get("source", "unknown")],
            }
        else:
            # Fusionner avec existant
            existing = fused[matched_key]
            existing["data"].update({k: v for k, v in record.items() if k not in ["title", "source"]})
            if record.get("source") not in existing["sources"]:
                existing["sources"].append(record.get("source"))

    merged_count = len(fused)
    logger.info(f"✓ Réconciliation: {merged_count} films fusionnés")

    return {
        "merged_records": fused,
        "merged_count": merged_count,
        "spark_result": spark_result,
    }


# =====================
# TASK 7: SUPABASE PERSISTENCE
# =====================

@task(name="Task 7: Supabase Persistence", retries=1)
def persist_final_dataset(reconciliation: Dict[str, Any]) -> Dict[str, Any]:
    """
    Persiste les données finales dans Supabase.
    Task 7 du DAG - Dernière étape de persistance.
    """
    logger = get_run_logger()
    logger.info("💾 Tâche 7: Persistance Supabase...")

    merged = reconciliation.get("merged_records", {})
    merged_count = reconciliation.get("merged_count", 0)

    if not merged:
        logger.warning("⚠️ Aucun enregistrement à persister")
        return {"persisted": 0, "message": "Aucun enregistrement"}

    payload = []
    for title, movie_data in merged.items():
        payload.append({
            "title": movie_data.get("title", title),
            "metadata": json.dumps(movie_data.get("data", {})),
            "sources": ", ".join(movie_data.get("sources", [])),
            "processed_at": "now()",
        })

    try:
        supabase = get_supabase_client()
        # Insert with upsert on title
        response = supabase.from_("horror_movies").upsert(
            payload,
            on_conflict="title"
        ).execute()
        
        logger.info(f"✓ {len(payload)} enregistrements persistés dans Supabase")
        return {
            "persisted": len(payload),
            "total_merged": merged_count,
            "status": "success",
        }
    except Exception as exc:
        logger.error(f"✗ Erreur Supabase: {exc}")
        return {
            "persisted": 0,
            "error": str(exc),
            "status": "failed",
        }


# =====================
# MAIN FLOW ORCHESTRATION
# =====================

@flow(
    name="HorRAGor Data Orchestration",
    description="Pipeline d'orchestration complet du HorRAGor BOT - 7 tâches",
    task_runner=ConcurrentTaskRunner(max_workers=4),
)
def orchestrate_horragor_flow() -> Dict[str, Any]:
    """
    Orchestre le workflow complet HorRAGor:
    - Tasks 1-4: Extraction parallèle de données
    - Task 5: Traitement Spark (parallèle aux autres)
    - Task 6: Réconciliation fuzzy (dépend de 1-5)
    - Task 7: Persistance Supabase (dépend de 6)
    """
    logger = get_run_logger()
    logger.info("=" * 60)
    logger.info("🎬 DÉMARRAGE ORCHESTRATION HORRAGOR")
    logger.info("=" * 60)

    # Submit tasks 1-4 in parallel
    tmdb_future = extract_tmdb_metadata.submit()
    rotten_future = scrape_rotten_tomatoes.submit()
    local_future = extract_local_database.submit()
    external_future = load_external_datasource.submit()
    
    # Submit task 5 in parallel
    spark_future = spark_text_processing.submit()

    # Task 6 depends on all above
    reconciliation_future = reconcile_data.submit(
        tmdb_future,
        rotten_future,
        local_future,
        external_future,
        spark_future,
    )

    # Task 7 depends on task 6
    final_result = persist_final_dataset.submit(reconciliation_future)
    
    result = final_result.result()
    
    logger.info("=" * 60)
    logger.info(f"✓ ORCHESTRATION TERMINÉE - {result.get('persisted', 0)} films persistés")
    logger.info("=" * 60)
    
    return result
