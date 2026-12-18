from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.model_service import get_model_info, model_mode, predict_depression
from backend.schemas import (
    HealthResponse,
    ModelInfoResponse,
    PredictionRequest,
    PredictionResponse,
    StudentCreate,
    StudentUpdate,
)


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="Student Depression Prediction",
    description=(
        "Educational ML application for estimating student depression risk "
        "from survey-style inputs."
    ),
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

# Temporary in-memory storage for CRUD practice
students_store: dict[int, dict] = {}
next_student_id = 1

# =========================
# CRUD Operations - Students
# =========================

@app.post("/students", status_code=status.HTTP_201_CREATED)
def create_student(student: StudentCreate):
    global next_student_id

    student_id = next_student_id
    next_student_id += 1

    student_data = {
        "id": student_id,
        **student.model_dump()
    }

    students_store[student_id] = student_data

    return student_data


@app.get("/students")
def get_students():
    return list(students_store.values())


@app.get("/students/{student_id}")
def get_student(student_id: int):
    student = students_store.get(student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return student


@app.put("/students/{student_id}")
def replace_student(
    student_id: int,
    student: StudentCreate
):
    if student_id not in students_store:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    student_data = {
        "id": student_id,
        **student.model_dump()
    }

    students_store[student_id] = student_data

    return student_data


@app.patch("/students/{student_id}")
def update_student(
    student_id: int,
    student: StudentUpdate
):
    if student_id not in students_store:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    updates = student.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update"
        )

    students_store[student_id].update(updates)

    return students_store[student_id]


@app.delete("/students/{student_id}")
def delete_student(student_id: int):
    if student_id not in students_store:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    del students_store[student_id]

    return {
        "message": "Student deleted successfully",
        "student_id": student_id
    }

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health", response_model=HealthResponse)
def health():
    mode = model_mode()

    return {
        "status": "healthy",
        "model_loaded": mode == "model",
        "mode": mode,
    }


@app.get("/model-info", response_model=ModelInfoResponse)
def model_info():
    return get_model_info()


@app.post("/predict", response_model=PredictionResponse)
def predict(request: PredictionRequest):
    return predict_depression(request)
