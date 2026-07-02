import json


def main() -> None:
    summary = {
        "processed_rows": 0,
        "message": "Traitement Spark simulé. Aucune exécution cluster réelle détectée.",
    }
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
