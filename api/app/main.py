from fastapi import FastAPI

app = FastAPI(title="Embeddable Widget & Lead Capture Platform")


# A plain health route with no dependencies, so Docker and the
# evaluator can confirm the process is alive before anything else is wired up.
@app.get("/health")
def health_check():
    return {"status": "ok"}