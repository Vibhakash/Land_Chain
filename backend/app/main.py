"""
LandChain FastAPI application entry point.

Run with:
    cd backend
    uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.mongodb import close_db, init_db
from app.services.blockchain_service import init_blockchain

# ── Routers ───────────────────────────────────────────────────────────────────
from app.api.routes.auth          import router as auth_router
from app.api.routes.users         import router as users_router
from app.api.routes.land          import router as land_router
from app.api.routes.transfer      import router as transfer_router
from app.api.routes.documents     import router as documents_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.disputes      import router as disputes_router
from app.api.routes.certificates  import router as certificates_router
from app.api.routes.loans         import router as loans_router
from app.api.routes.admin         import router as admin_router
from app.api.routes.reports       import router as reports_router


# ── Lifespan (startup / shutdown) ─────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise services on startup; clean up on shutdown."""
    # 1. Connect to MongoDB Atlas + register Beanie models
    await init_db()
    print("[OK] MongoDB connected")

    # 2. Connect to Polygon Amoy via Alchemy + load ABIs
    try:
        init_blockchain()
        print("[OK] Blockchain service initialised (Polygon Amoy)")
    except Exception as exc:
        # Don't crash the API if the node is temporarily unreachable
        print(f"[WARN] Blockchain init warning: {exc}")

    yield  # ← app runs here

    await close_db()
    print("[OK] MongoDB disconnected")


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="LandChain API",
    description=(
        "Blockchain-based land registration system for Polygon Amoy testnet. "
        "Manage land NFTs, ownership transfers, disputes, and certificates."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",   # Next.js dev server
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────────────────────────

PREFIX = "/api/v1"

app.include_router(auth_router,          prefix=PREFIX)
app.include_router(users_router,         prefix=PREFIX)
app.include_router(land_router,          prefix=PREFIX)
app.include_router(transfer_router,      prefix=PREFIX)
app.include_router(documents_router,     prefix=PREFIX)
app.include_router(notifications_router, prefix=PREFIX)
app.include_router(disputes_router,      prefix=PREFIX)
app.include_router(certificates_router,  prefix=PREFIX)
app.include_router(loans_router,         prefix=PREFIX)
app.include_router(admin_router,         prefix=PREFIX)
app.include_router(reports_router,       prefix=PREFIX)


# ── Health check ──────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
async def health():
    """Quick liveness check — returns 200 if the API is running."""
    return {"status": "ok", "service": "LandChain API", "version": "1.0.0"}
