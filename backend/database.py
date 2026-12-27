import sqlite3
import re
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "ece_topics.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def normalize_topic(value):
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def make_topic_key(year, semester, subject_name, unit_number, topic):
    return (
        f"{year}|{semester}|{normalize_topic(subject_name)}|"
        f"{unit_number}|{normalize_topic(topic)}"
    )


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

def initialize_database():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS gate_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                section_number INTEGER NOT NULL,
                section_name TEXT NOT NULL,
                subject_area TEXT NOT NULL,
                topic TEXT NOT NULL,
                level TEXT DEFAULT 'Intermediate',
                description TEXT,
                topic_key TEXT UNIQUE NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS gate_topic_selections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id INTEGER NOT NULL UNIQUE,
                selected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (topic_id) REFERENCES gate_topics(id)
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_gate_sections
            ON gate_topics(section_number, subject_area)
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS syllabus_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                semester INTEGER NOT NULL,
                subject_code TEXT,
                subject_name TEXT NOT NULL,
                unit_number INTEGER NOT NULL,
                unit_title TEXT NOT NULL,
                topic TEXT NOT NULL,
                level TEXT DEFAULT 'Intermediate',
                description TEXT,
                topic_key TEXT UNIQUE NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS topic_selections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id INTEGER NOT NULL UNIQUE,
                selected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (topic_id) REFERENCES syllabus_topics(id)
            )
        """)

        # Safely rebuild College topic keys.
        rows = cursor.execute("""
            SELECT id, year, semester, subject_name,
                   unit_number, topic
            FROM syllabus_topics
            ORDER BY id
        """).fetchall()

        for row in rows:
            cursor.execute("""
                UPDATE syllabus_topics
                SET topic_key = ?
                WHERE id = ?
            """, (f"__migration__{row['id']}", row["id"]))

        used_keys = set()

        for row in rows:
            base_key = make_topic_key(
                row["year"],
                row["semester"],
                row["subject_name"],
                row["unit_number"],
                row["topic"]
            )

            new_key = base_key

            if new_key in used_keys:
                new_key = f"{base_key}|legacy-{row['id']}"

            used_keys.add(new_key)

            cursor.execute("""
                UPDATE syllabus_topics
                SET topic_key = ?
                WHERE id = ?
            """, (new_key, row["id"]))

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_syllabus_filters
            ON syllabus_topics(year, semester, subject_name, unit_number)
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# COLLEGE MODE - SAVE TOPICS
# =========================================================

def save_generated_topic(
    year, semester, subject_code, subject_name,
    unit_number, unit_title, topic,
    level="Intermediate", description=""
):
    topic = topic.strip()

    if not topic:
        return None

    topic_key = make_topic_key(
        year, semester, subject_name, unit_number, topic
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO syllabus_topics (
                year, semester, subject_code, subject_name,
                unit_number, unit_title, topic, level,
                description, topic_key
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            year, semester, subject_code, subject_name,
            unit_number, unit_title, topic, level,
            description, topic_key
        ))

        result = cursor.execute("""
            SELECT * FROM syllabus_topics WHERE topic_key = ?
        """, (topic_key,)).fetchone()

        connection.commit()
        return dict(result) if result else None

    finally:
        connection.close()


def save_topics_bulk(topics):
    connection = get_connection()
    added = 0

    try:
        cursor = connection.cursor()

        for item in topics:
            topic = item["topic"].strip()

            if not topic:
                continue

            topic_key = make_topic_key(
                item["year"],
                item["semester"],
                item["subject_name"],
                item["unit_number"],
                topic
            )

            cursor.execute("""
                INSERT OR IGNORE INTO syllabus_topics (
                    year, semester, subject_code, subject_name,
                    unit_number, unit_title, topic, level,
                    description, topic_key
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item["year"], item["semester"],
                item.get("subject_code"),
                item["subject_name"], item["unit_number"],
                item["unit_title"], topic,
                item.get("level", "Intermediate"),
                item.get("description", ""), topic_key
            ))

            if cursor.rowcount == 1:
                added += 1

        connection.commit()
        return added

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# COLLEGE MODE - GET UNSELECTED TOPICS
# =========================================================

def get_unselected_topics(
    year=None, semester=None, subject_name=None,
    unit_number=None, limit=None
):
    connection = get_connection()

    try:
        query = """
            SELECT * FROM syllabus_topics
            WHERE id NOT IN (
                SELECT topic_id FROM topic_selections
            )
        """

        values = []

        if year is not None:
            query += " AND year = ?"
            values.append(year)

        if semester is not None:
            query += " AND semester = ?"
            values.append(semester)

        if subject_name:
            query += " AND subject_name = ?"
            values.append(subject_name)

        if unit_number is not None:
            query += " AND unit_number = ?"
            values.append(unit_number)

        query += " ORDER BY RANDOM()"

        return [
            dict(row)
            for row in connection.execute(query, values).fetchall()
        ]

    finally:
        connection.close()


# =========================================================
# COLLEGE MODE - SELECTION AND HISTORY
# =========================================================

def mark_topic_selected(topic_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO topic_selections (topic_id)
            VALUES (?)
        """, (topic_id,))

        inserted = cursor.rowcount == 1
        connection.commit()

        return inserted

    finally:
        connection.close()


def clear_selection_history():
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM topic_selections")
        deleted = cursor.rowcount
        connection.commit()
        return deleted

    finally:
        connection.close()


def get_selection_history():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT syllabus_topics.*, topic_selections.selected_at
            FROM topic_selections
            JOIN syllabus_topics
            ON syllabus_topics.id = topic_selections.topic_id
            ORDER BY topic_selections.selected_at DESC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_selected_topic_names(
    year=None, semester=None, subject_name=None, unit_number=None
):
    connection = get_connection()

    try:
        query = """
            SELECT syllabus_topics.topic
            FROM syllabus_topics
            JOIN topic_selections
            ON syllabus_topics.id = topic_selections.topic_id
            WHERE 1 = 1
        """

        values = []

        if year is not None:
            query += " AND syllabus_topics.year = ?"
            values.append(year)

        if semester is not None:
            query += " AND syllabus_topics.semester = ?"
            values.append(semester)

        if subject_name:
            query += " AND syllabus_topics.subject_name = ?"
            values.append(subject_name)

        if unit_number is not None:
            query += " AND syllabus_topics.unit_number = ?"
            values.append(unit_number)

        return [
            row["topic"]
            for row in connection.execute(query, values).fetchall()
        ]

    finally:
        connection.close()


# =========================================================
# GATE MODE - SAVE TOPICS
# =========================================================

def save_gate_topics_bulk(topics):
    connection = get_connection()
    added = 0

    try:
        cursor = connection.cursor()

        for item in topics:
            topic = item["topic"].strip()

            if not topic:
                continue

            topic_key = (
                f"{item['section_number']}|"
                f"{normalize_topic(item['subject_area'])}|"
                f"{normalize_topic(topic)}"
            )

            cursor.execute("""
                INSERT OR IGNORE INTO gate_topics (
                    section_number, section_name, subject_area,
                    topic, level, description, topic_key
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                item["section_number"], item["section_name"],
                item["subject_area"], topic,
                item.get("level", "Intermediate"),
                item.get("description", ""), topic_key
            ))

            if cursor.rowcount == 1:
                added += 1

        connection.commit()
        return added

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# GATE MODE - GET UNSELECTED TOPICS
# =========================================================

def get_unselected_gate_topics(
    section_number=None, subject_area=None, limit=None
):
    connection = get_connection()

    try:
        query = """
            SELECT * FROM gate_topics
            WHERE id NOT IN (
                SELECT topic_id FROM gate_topic_selections
            )
        """

        values = []

        if section_number is not None:
            query += " AND section_number = ?"
            values.append(section_number)

        if subject_area:
            query += " AND subject_area = ?"
            values.append(subject_area)

        query += " ORDER BY RANDOM()"

        return [
            dict(row)
            for row in connection.execute(query, values).fetchall()
        ]

    finally:
        connection.close()


# =========================================================
# GATE MODE - SELECTION AND HISTORY
# =========================================================

def mark_gate_topic_selected(topic_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO gate_topic_selections (topic_id)
            VALUES (?)
        """, (topic_id,))

        inserted = cursor.rowcount == 1
        connection.commit()
        return inserted

    finally:
        connection.close()


def get_gate_selection_history():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT gate_topics.*, gate_topic_selections.selected_at
            FROM gate_topic_selections
            JOIN gate_topics
            ON gate_topics.id = gate_topic_selections.topic_id
            ORDER BY gate_topic_selections.selected_at DESC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def clear_gate_selection_history():
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM gate_topic_selections")
        deleted = cursor.rowcount
        connection.commit()
        return deleted

    finally:
        connection.close()


def get_gate_filter_options():
    connection = get_connection()

    try:
        sections = connection.execute("""
            SELECT DISTINCT section_number, section_name
            FROM gate_topics
            ORDER BY section_number
        """).fetchall()

        subjects = connection.execute("""
            SELECT DISTINCT subject_area
            FROM gate_topics
            ORDER BY subject_area
        """).fetchall()

        return {
            "sections": [dict(row) for row in sections],
            "subjects": [row["subject_area"] for row in subjects]
        }

    finally:
        connection.close()


# =========================================================
# TOPIC COVERAGE TRACKING
# =========================================================

def _coverage_result(total, selected):
    total = total or 0
    selected = selected or 0

    return {
        "total_topics": total,
        "selected_topics": selected,
        "remaining_topics": total - selected,
        "completion_percentage": round(
            selected * 100 / total, 1
        ) if total else 0
    }


def get_college_topic_coverage(
    year=None, semester=None, subject_name=None, unit_number=None
):
    connection = get_connection()

    try:
        query = """
            SELECT COUNT(*) AS total_topics,
                   COUNT(ts.topic_id) AS selected_topics
            FROM syllabus_topics s
            LEFT JOIN topic_selections ts ON s.id = ts.topic_id
            WHERE 1 = 1
        """

        values = []

        if year is not None:
            query += " AND s.year = ?"
            values.append(year)

        if semester is not None:
            query += " AND s.semester = ?"
            values.append(semester)

        if subject_name:
            query += " AND s.subject_name = ?"
            values.append(subject_name)

        if unit_number is not None:
            query += " AND s.unit_number = ?"
            values.append(unit_number)

        row = connection.execute(query, values).fetchone()

        return _coverage_result(
            row["total_topics"], row["selected_topics"]
        )

    finally:
        connection.close()


def get_gate_topic_coverage(section_number=None, subject_area=None):
    connection = get_connection()

    try:
        query = """
            SELECT COUNT(*) AS total_topics,
                   COUNT(gs.topic_id) AS selected_topics
            FROM gate_topics g
            LEFT JOIN gate_topic_selections gs ON g.id = gs.topic_id
            WHERE 1 = 1
        """

        values = []

        if section_number is not None:
            query += " AND g.section_number = ?"
            values.append(section_number)

        if subject_area:
            query += " AND g.subject_area = ?"
            values.append(subject_area)

        row = connection.execute(query, values).fetchone()

        return _coverage_result(
            row["total_topics"], row["selected_topics"]
        )

    finally:
        connection.close()


# =========================================================
# DETAILED STUDY ANALYTICS
# =========================================================

def get_college_detailed_analytics():
    connection = get_connection()

    try:
        subjects_query = """
            SELECT
                s.year, s.semester, s.subject_name,
                COUNT(s.id) AS total_topics,
                COUNT(ts.topic_id) AS selected_topics
            FROM syllabus_topics s
            LEFT JOIN topic_selections ts ON s.id = ts.topic_id
            GROUP BY s.year, s.semester, s.subject_name
            ORDER BY s.year, s.semester, s.subject_name
        """

        units_query = """
            SELECT
                s.year, s.semester, s.subject_name,
                s.unit_number, s.unit_title,
                COUNT(s.id) AS total_topics,
                COUNT(ts.topic_id) AS selected_topics
            FROM syllabus_topics s
            LEFT JOIN topic_selections ts ON s.id = ts.topic_id
            GROUP BY
                s.year, s.semester, s.subject_name,
                s.unit_number, s.unit_title
            ORDER BY
                s.year, s.semester, s.subject_name, s.unit_number
        """

        subjects = [
            {
                "year": row["year"],
                "semester": row["semester"],
                "subject_name": row["subject_name"],
                **_coverage_result(
                    row["total_topics"], row["selected_topics"]
                )
            }
            for row in connection.execute(subjects_query).fetchall()
        ]

        units = [
            {
                "year": row["year"],
                "semester": row["semester"],
                "subject_name": row["subject_name"],
                "unit_number": row["unit_number"],
                "unit_title": row["unit_title"],
                **_coverage_result(
                    row["total_topics"], row["selected_topics"]
                )
            }
            for row in connection.execute(units_query).fetchall()
        ]

        return {"subjects": subjects, "units": units}

    finally:
        connection.close()


def get_gate_detailed_analytics():
    connection = get_connection()

    try:
        subjects_query = """
            SELECT
                g.section_number, g.section_name, g.subject_area,
                COUNT(g.id) AS total_topics,
                COUNT(gs.topic_id) AS selected_topics
            FROM gate_topics g
            LEFT JOIN gate_topic_selections gs ON g.id = gs.topic_id
            GROUP BY g.section_number, g.section_name, g.subject_area
            ORDER BY g.section_number, g.subject_area
        """

        sections_query = """
            SELECT
                g.section_number, g.section_name,
                COUNT(g.id) AS total_topics,
                COUNT(gs.topic_id) AS selected_topics
            FROM gate_topics g
            LEFT JOIN gate_topic_selections gs ON g.id = gs.topic_id
            GROUP BY g.section_number, g.section_name
            ORDER BY g.section_number
        """

        subjects = [
            {
                "section_number": row["section_number"],
                "section_name": row["section_name"],
                "subject_area": row["subject_area"],
                **_coverage_result(
                    row["total_topics"], row["selected_topics"]
                )
            }
            for row in connection.execute(subjects_query).fetchall()
        ]

        sections = [
            {
                "section_number": row["section_number"],
                "section_name": row["section_name"],
                **_coverage_result(
                    row["total_topics"], row["selected_topics"]
                )
            }
            for row in connection.execute(sections_query).fetchall()
        ]

        return {"subjects": subjects, "sections": sections}

    finally:
        connection.close()