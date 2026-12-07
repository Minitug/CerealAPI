from fastapi import FastAPI
from backend.Routers.cereal_router import router as cereal_router

app = FastAPI(title="Cereal API", version="0.1.0")

app.include_router(cereal_router)


@app.get("/api/health")
def health_check():
    return {"message": "Welcome to the Cereal API!"}