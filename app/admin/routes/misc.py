from fastapi import APIRouter

router = APIRouter()

@router.get("/healthz")
async def healthz():
    """
        healthcheck:
          test: [ "CMD", "curl", "-f", "http://localhost:8002/healthz" ]
          interval: 10s
          retries: 5
    """
    return {"status": "ok"}