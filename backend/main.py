"""
ACAPA — Adaptive Conflict-Aware Pricing Algorithm
FastAPI Backend Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.products import router as products_router
from routes.predictions import router as predictions_router
from routes.acapa import router as acapa_router
from routes.feedback import router as feedback_router
from routes.stabilization import router as stabilization_router

app = FastAPI(
    title="ACAPA API",
    description="Adaptive Conflict-Aware Pricing Intelligence Backend",
    version="1.0.0"
)

# Enable CORS restricted to React frontend development servers
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(products_router)
app.include_router(predictions_router)
app.include_router(acapa_router)
app.include_router(feedback_router)
app.include_router(stabilization_router)


@app.get("/api/health")
def health_check():
    """
    Health check endpoint to verify backend status.
    """
    return {
        "status": "ok",
        "system": "ACAPA"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
