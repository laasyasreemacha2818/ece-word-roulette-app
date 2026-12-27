
import os
import json
from contextlib import asynccontextmanager
from typing import Optional

from dotenv import load_dotenv
from google import genai
from google.genai import types

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import (
    initialize_database,
    get_connection,
    get_unselected_topics,
    save_topics_bulk,
    mark_topic_selected,
    get_selection_history,
    clear_selection_history,
    get_unselected_gate_topics,
    mark_gate_topic_selected,
    get_gate_selection_history,
    clear_gate_selection_history,
    get_gate_filter_options,
        get_college_topic_coverage,
    get_gate_topic_coverage,
        get_college_detailed_analytics,
    get_gate_detailed_analytics,
)

from catalogue import get_catalogue

load_dotenv()


# ==================================================
# DATABASE INITIALIZATION
# ==================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()

    catalogue_topics = get_catalogue()
    added = save_topics_bulk(catalogue_topics)

    print(f"College catalogue topics available: {len(catalogue_topics)}")
    print(f"New College topics inserted: {added}")

    gate_options = get_gate_filter_options()

    print("GATE 2027 catalogue is ready.")
    print(f"GATE subject areas available: {len(gate_options['subjects'])}")

    yield


# ==================================================
# FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="ECE Roulette API",
    description="College ECE syllabus and GATE 2027 topic preparation platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================================================
# REQUEST MODELS
# ==================================================

class TopicRequest(BaseModel):
    year: Optional[int] = None
    semester: Optional[int] = None
    subject_name: Optional[str] = None
    unit_number: Optional[int] = None


class SelectTopicRequest(BaseModel):
    topic_id: int


class GateTopicRequest(BaseModel):
    section_number: Optional[int] = None
    subject_area: Optional[str] = None


class SelectGateTopicRequest(BaseModel):
    topic_id: int


# ==================================================
# BASIC ENDPOINTS
# ==================================================

@app.get("/")
def home():
    return {"message": "ECE Roulette API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


# ==================================================
# COLLEGE MODE
# ==================================================

@app.get("/catalogue-count")
def catalogue_count():
    connection = get_connection()

    try:
        total = connection.execute(
            "SELECT COUNT(*) FROM syllabus_topics"
        ).fetchone()[0]

        available = connection.execute("""
            SELECT COUNT(*)
            FROM syllabus_topics
            WHERE id NOT IN (
                SELECT topic_id FROM topic_selections
            )
        """).fetchone()[0]

        return {
            "total_topics": total,
            "available_topics": available,
            "selected_topics": total - available
        }

    finally:
        connection.close()


@app.get("/filter-options")
def filter_options(
    year: Optional[int] = None,
    semester: Optional[int] = None,
    subject_name: Optional[str] = None
):
    connection = get_connection()

    try:
        years = [
            row[0] for row in connection.execute("""
                SELECT DISTINCT year
                FROM syllabus_topics
                ORDER BY year
            """).fetchall()
        ]

        semester_query = """
            SELECT DISTINCT semester
            FROM syllabus_topics
            WHERE 1=1
        """
        semester_params = []

        if year is not None:
            semester_query += " AND year = ?"
            semester_params.append(year)

        semester_query += " ORDER BY semester"

        semesters = [
            row[0]
            for row in connection.execute(
                semester_query, semester_params
            ).fetchall()
        ]

        subject_query = """
            SELECT DISTINCT subject_name
            FROM syllabus_topics
            WHERE 1=1
        """
        subject_params = []

        if year is not None:
            subject_query += " AND year = ?"
            subject_params.append(year)

        if semester is not None:
            subject_query += " AND semester = ?"
            subject_params.append(semester)

        subject_query += " ORDER BY subject_name"

        subjects = [
            row[0]
            for row in connection.execute(
                subject_query, subject_params
            ).fetchall()
        ]

        unit_query = """
            SELECT DISTINCT unit_number
            FROM syllabus_topics
            WHERE 1=1
        """
        unit_params = []

        if year is not None:
            unit_query += " AND year = ?"
            unit_params.append(year)

        if semester is not None:
            unit_query += " AND semester = ?"
            unit_params.append(semester)

        if subject_name:
            unit_query += " AND subject_name = ?"
            unit_params.append(subject_name)

        unit_query += " ORDER BY unit_number"

        units = [
            row[0]
            for row in connection.execute(
                unit_query, unit_params
            ).fetchall()
        ]

        return {
            "years": years,
            "semesters": semesters,
            "subjects": subjects,
            "units": units
        }

    finally:
        connection.close()


# ==================================================
# COLLEGE MODE - GENERATE TOPICS
# ==================================================

@app.post("/generate-topic")
def generate_topic(request: TopicRequest):

    if request.year is not None and request.year not in range(1, 5):
        raise HTTPException(400, "Year must be between 1 and 4.")

    if request.semester is not None and request.semester not in range(1, 8):
        raise HTTPException(400, "Semester must be between 1 and 7.")

    topics = get_unselected_topics(
        year=request.year,
        semester=request.semester,
        subject_name=request.subject_name,
        unit_number=request.unit_number,
    )

    if topics:
        return {
            "message": "Topics retrieved from the ECE catalogue",
            "count": len(topics),
            "topics": topics,
        }

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=404,
            detail="No unselected catalogue topics found for these filters."
        )

    prompt = f"""
You are an expert Electronics and Communication Engineering professor.

Generate 6 distinct individual ECE study concepts.

Year: {request.year or "1 to 4"}
Semester: {request.semester or "1 or 2"}
Subject: {request.subject_name or "Relevant ECE subject"}
Unit: {request.unit_number or "Suitable unit"}

Return only a JSON list.

Each object must contain:
year, semester, subject_name, unit_number,
unit_title, topic_name, description.

Every topic must be a specific technical concept.
Avoid repeated concepts and unrelated subjects.
"""

    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.7,
            ),
        )

        generated_data = json.loads(response.text)

        if not isinstance(generated_data, list):
            raise ValueError("AI response is not a JSON list.")

        new_topics = []

        for item in generated_data:
            year = int(item["year"])
            semester = int(item["semester"])
            subject = str(item["subject_name"]).strip()
            unit = int(item["unit_number"])
            topic = str(item["topic_name"]).strip()

            if year not in range(1, 5):
                continue

            if semester not in range(1, 8):
                continue

            if request.year is not None and year != request.year:
                continue

            if request.semester is not None and semester != request.semester:
                continue

            if request.subject_name and subject.lower() != request.subject_name.lower():
                continue

            if request.unit_number is not None and unit != request.unit_number:
                continue

            if not topic or not subject or unit < 1:
                continue

            new_topics.append({
                "year": year,
                "semester": semester,
                "subject_code": item.get("subject_code", ""),
                "subject_name": subject,
                "unit_number": unit,
                "unit_title": item.get("unit_title", ""),
                "topic": topic,
                "level": item.get("level", "Intermediate"),
                "description": item.get("description", ""),
            })

        if not new_topics:
            raise HTTPException(
                status_code=404,
                detail="AI did not return valid matching topics."
            )

        added = save_topics_bulk(new_topics)

        topics = get_unselected_topics(
            year=request.year,
            semester=request.semester,
            subject_name=request.subject_name,
            unit_number=request.unit_number,
        )

        if not topics:
            raise HTTPException(
                status_code=404,
                detail="No new unselected topics were added."
            )

        return {
            "message": "AI catalogue expansion completed",
            "new_topics_added": added,
            "count": len(topics),
            "topics": topics,
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Topic generation failed: {str(error)}"
        )


@app.post("/select-topic")
def select_topic(request: SelectTopicRequest):

    selected = mark_topic_selected(request.topic_id)

    if not selected:
        raise HTTPException(
            status_code=400,
            detail="Topic already selected or does not exist."
        )

    return {"message": "Topic selected successfully"}


@app.get("/history")
def history():
    return {"history": get_selection_history()}


@app.delete("/history")
def clear_history():
    deleted_count = clear_selection_history()

    return {
        "message": "Selection history cleared successfully",
        "deleted_count": deleted_count
    }


# ==================================================
# GATE 2027 MODE
# ==================================================

@app.get("/gate/filter-options")
def gate_filter_options():
    options = get_gate_filter_options()

    return {
        "sections": options["sections"],
        "subjects": options["subjects"],
    }


@app.post("/gate/generate-topic")
def generate_gate_topic(request: GateTopicRequest):

    if (
        request.section_number is not None
        and request.section_number not in range(1, 9)
    ):
        raise HTTPException(
            status_code=400,
            detail="GATE section number must be between 1 and 8."
        )

    topics = get_unselected_gate_topics(
        section_number=request.section_number,
        subject_area=request.subject_area,
    )

    if not topics:
        raise HTTPException(
            status_code=404,
            detail="No unselected GATE topics found for these filters."
        )

    return {
        "message": "GATE 2027 topics retrieved successfully",
        "count": len(topics),
        "topics": topics,
    }


@app.post("/gate/select-topic")
def select_gate_topic(request: SelectGateTopicRequest):

    selected = mark_gate_topic_selected(request.topic_id)

    if not selected:
        raise HTTPException(
            status_code=400,
            detail="GATE topic already selected or does not exist."
        )

    return {
        "message": "GATE topic selected successfully"
    }


@app.get("/gate/history")
def gate_history():
    return {
        "history": get_gate_selection_history()
    }


@app.delete("/gate/history")
def clear_gate_history():
    deleted_count = clear_gate_selection_history()

    return {
        "message": "GATE selection history cleared successfully",
        "deleted_count": deleted_count
    }
# ==================================================
# TOPIC COVERAGE API
# ==================================================

@app.get("/coverage")
def college_coverage(
    year: Optional[int] = None,
    semester: Optional[int] = None,
    subject_name: Optional[str] = None,
    unit_number: Optional[int] = None
):
    return get_college_topic_coverage(
        year=year,
        semester=semester,
        subject_name=subject_name,
        unit_number=unit_number
    )


@app.get("/gate/coverage")
def gate_coverage(
    section_number: Optional[int] = None,
    subject_area: Optional[str] = None
):
    return get_gate_topic_coverage(
        section_number=section_number,
        subject_area=subject_area
    )
# =========================================================
# DETAILED STUDY ANALYTICS
# =========================================================

def get_college_detailed_analytics():
    connection = get_connection()

    try:
        # Subject-wise progress
        subject_rows = connection.execute("""
            SELECT
                s.year,
                s.semester,
                s.subject_name,
                COUNT(s.id) AS total_topics,
                COUNT(ts.topic_id) AS selected_topics
            FROM syllabus_topics s
            LEFT JOIN topic_selections ts
                ON s.id = ts.topic_id
            GROUP BY s.year, s.semester, s.subject_name
            ORDER BY s.year, s.semester, s.subject_name
        """).fetchall()

        subjects = []

        for row in subject_rows:
            total = row["total_topics"]
            selected = row["selected_topics"]

            subjects.append({
                "year": row["year"],
                "semester": row["semester"],
                "subject_name": row["subject_name"],
                "total_topics": total,
                "selected_topics": selected,
                "remaining_topics": total - selected,
                "completion_percentage": round(
                    selected * 100 / total, 1
                ) if total else 0
            })

        # Unit-wise progress
        unit_rows = connection.execute("""
            SELECT
                s.year,
                s.semester,
                s.subject_name,
                s.unit_number,
                s.unit_title,
                COUNT(s.id) AS total_topics,
                COUNT(ts.topic_id) AS selected_topics
            FROM syllabus_topics s
            LEFT JOIN topic_selections ts
                ON s.id = ts.topic_id
            GROUP BY
                s.year,
                s.semester,
                s.subject_name,
                s.unit_number,
                s.unit_title
            ORDER BY
                s.year,
                s.semester,
                s.subject_name,
                s.unit_number
        """).fetchall()

        units = []

        for row in unit_rows:
            total = row["total_topics"]
            selected = row["selected_topics"]

            units.append({
                "year": row["year"],
                "semester": row["semester"],
                "subject_name": row["subject_name"],
                "unit_number": row["unit_number"],
                "unit_title": row["unit_title"],
                "total_topics": total,
                "selected_topics": selected,
                "remaining_topics": total - selected,
                "completion_percentage": round(
                    selected * 100 / total, 1
                ) if total else 0
            })

        return {
            "subjects": subjects,
            "units": units
        }

    finally:
        connection.close()


def get_gate_detailed_analytics():
    connection = get_connection()

    try:
        # GATE subject-wise progress
        subject_rows = connection.execute("""
            SELECT
                g.section_number,
                g.section_name,
                g.subject_area,
                COUNT(g.id) AS total_topics,
                COUNT(gs.topic_id) AS selected_topics
            FROM gate_topics g
            LEFT JOIN gate_topic_selections gs
                ON g.id = gs.topic_id
            GROUP BY
                g.section_number,
                g.section_name,
                g.subject_area
            ORDER BY
                g.section_number,
                g.subject_area
        """).fetchall()

        subjects = []

        for row in subject_rows:
            total = row["total_topics"]
            selected = row["selected_topics"]

            subjects.append({
                "section_number": row["section_number"],
                "section_name": row["section_name"],
                "subject_area": row["subject_area"],
                "total_topics": total,
                "selected_topics": selected,
                "remaining_topics": total - selected,
                "completion_percentage": round(
                    selected * 100 / total, 1
                ) if total else 0
            })

        # Section-wise progress
        section_rows = connection.execute("""
            SELECT
                g.section_number,
                g.section_name,
                COUNT(g.id) AS total_topics,
                COUNT(gs.topic_id) AS selected_topics
            FROM gate_topics g
            LEFT JOIN gate_topic_selections gs
                ON g.id = gs.topic_id
            GROUP BY g.section_number, g.section_name
            ORDER BY g.section_number
        """).fetchall()

        sections = []

        for row in section_rows:
            total = row["total_topics"]
            selected = row["selected_topics"]

            sections.append({
                "section_number": row["section_number"],
                "section_name": row["section_name"],
                "total_topics": total,
                "selected_topics": selected,
                "remaining_topics": total - selected,
                "completion_percentage": round(
                    selected * 100 / total, 1
                ) if total else 0
            })

        return {
            "subjects": subjects,
            "sections": sections
        }

    finally:
        connection.close()
        # ==================================================
# DETAILED ANALYTICS API
# ==================================================

@app.get("/analytics/college")
def college_detailed_analytics():
    return get_college_detailed_analytics()


@app.get("/analytics/gate")
def gate_detailed_analytics():
    return get_gate_detailed_analytics()