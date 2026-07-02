import asyncio

print("1 - Début chargement main.py")

from fastapi import FastAPI, HTTPException

print("2 - FastAPI importé")

from pydantic import BaseModel

print("3 - Pydantic importé")

from backend.api import router as api_router

print("4 - API Router importé")

from backend.orchestrator.prefect_flow import orchestrate_horragor_flow

print("5 - Prefect Flow importé")

app = FastAPI(
    title="HorRAGor API",
    description="API FastAPI asynchrone du back-end HorRAGor.",
)

print("6 - FastAPI app créée")

app.include_router(api_router)

print("7 - Router enregistré")


class OrchestrateRequest(BaseModel):

    run_name: str = "horragor_ingestion"


print("8 - Modèles Pydantic chargés")


@app.post("/orchestrate")
async def orchestrate(
    request: OrchestrateRequest
):

    print("9 - Endpoint /orchestrate appelé")

    try:

        print("10 - Lancement Prefect Flow")

        state = await asyncio.to_thread(
            orchestrate_horragor_flow
        )

        print("11 - Flow terminé")

        return {
            "status": state.state_name,
            "flow_id": str(state.id),
            "message": "Orchestration Prefect terminée.",
        }

    except Exception as exc:

        print(f"ERREUR FLOW : {exc}")

        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )


print("12 - Fin chargement main.py")