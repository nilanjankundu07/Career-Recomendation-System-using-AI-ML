
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import engine, Base
from ml.predict import load_bundle
from models import db_models  # noqa: F401

from routes.student_routes import router as student_router
from routes.career_routes import router as career_router
from routes.recommendation_routes import router as recommendation_router
from routes.ml_routes import router as ml_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.ml_bundle = load_bundle()
    if app.state.ml_bundle is None:
        print("WARNING: ML bundle not found. Run backend/ml/train_pipeline.py to enable /recommend/ml.")
    else:
        print(
            f"ML bundle loaded: {app.state.ml_bundle['model_name']} "
            f"(v{app.state.ml_bundle['model_version']}, {len(app.state.ml_bundle['classes'])} careers)"
        )
    yield
    app.state.ml_bundle = None


app = FastAPI(title="Cognivance Career Recommendation API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
"https://career-recomendation-system-using-a.vercel.app",    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

app.include_router(student_router)
app.include_router(career_router)
app.include_router(recommendation_router)
app.include_router(ml_router)


@app.get("/")
def home():
    return {"message": "Career Recommendation System Backend"}
