from fastapi import FastAPI

from backend.app.api.detections import router as detections_router


app = FastAPI(
    title="AI-Based Phishing and Cyber Threat Detection System",
    version="0.1.0",
)


@app.get("/")
def root():
    return {
        "project": "AI-Based Phishing and Cyber Threat Detection System",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


app.include_router(detections_router)
