from fastapi import FastAPI

app = FastAPI(
    title="Cereal API",
    version="0.1.0"
)


@app.get("/api/health")
def health_check():
    return {"message": "Welcome to the Cereal API!"}