from fastapi import FastAPI
from backend.Routers.cereal_router import router as cereal_router
from backend.Routers.manufacturer_router import router as manufacturer_router
from backend.Routers.cereal_type_router import router as cereal_type_router
from backend.Routers.auth_router import router as auth_router

app = FastAPI(title="Cereal API", version="0.1.0")

app.include_router(cereal_router)
app.include_router(manufacturer_router)
app.include_router(cereal_type_router)
app.include_router(auth_router)
app.include_router(cereal_type_router)


@app.get("/api/health")
def health_check():
    return {"message": "Welcome to the Cereal API!"}