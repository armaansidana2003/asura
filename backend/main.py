from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from routes import compilation, alchemist, cartographer

app = FastAPI(title="Asura Research Assistant")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(compilation.router, prefix="/compile", tags=["compilation"])
app.include_router(alchemist.router, prefix="/alchemist", tags=["alchemist"])
app.include_router(cartographer.router, prefix="/cartographer", tags=["cartographer"])

# Mount static files for research data
if os.path.exists("/app/research_data"):
    app.mount("/research_data", StaticFiles(directory="/app/research_data"), name="research_data")

@app.get("/")
async def root():
    return {"message": "Asura Research Assistant API", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "asura-backend"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)