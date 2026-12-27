# ECE Word Roulette

An interactive learning platform for Electronics and Communication Engineering (ECE) students.

## Features

- **College Mode:** Explore ECE topics based on the college syllabus.
- **GATE 2027 Mode:** Practice topics based on the GATE 2027 Electronics and Communication Engineering syllabus.
- **Topic Roulette:** Select topics randomly for focused study.
- **Non-repeating Topics:** Track selected topics and explore the remaining syllabus.
- **Separate History:** Maintain independent topic-selection history for College Mode and GATE Mode.

## Technologies Used

### Frontend
- React
- Vite
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- SQLite

## Running the Project

### Backend

```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn main:app --reload --port 8002
```

### Frontend

Open another terminal:

```powershell
npm install
npm run dev
```

## Project Goal

To make ECE syllabus preparation more interactive, organized, and engaging through topic-based learning and roulette-style selection.

---

Developed as an ECE learning project.