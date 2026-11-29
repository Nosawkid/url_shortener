from fastapi import FastAPI

app = FastAPI()


@app.get("/health")
def health() -> None:
    return {"status":"OK"}

