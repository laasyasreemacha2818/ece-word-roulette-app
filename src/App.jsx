
import { useState, useEffect, useRef } from "react";

import {
  Play,
  Pause,
  Cpu,
  Zap,
  BookOpen,
  Radio,
  CircuitBoard,
  ArrowLeft,
  GraduationCap,
  Target,
  CheckCircle2,
  Layers,
} from "lucide-react";

import {
  generateTopic,
  selectTopic,
  getHistory,
  clearHistory,
  getFilterOptions,
  generateGateTopic,
  selectGateTopic,
  getGateHistory,
  clearGateHistory,
  getGateFilterOptions,
  getCollegeCoverage,
  getGateCoverage,
  getCollegeAnalytics,
getGateAnalytics,
} from "./services/api";

import "./App.css";

// =====================================
// FORMAT TOPICS
// =====================================

function formatTopic(item) {
  return {
    id: item.id,
    name: item.topic || item.topic_name || item.name || "ECE Topic",
    subject: item.subject_name || item.subject || "ECE",
    level: item.level || "Intermediate",
    description: item.description || "",
  };
}

function formatGateTopic(item) {
  return {
    id: item.id,
    name: item.topic || item.topic_name || item.name || "GATE Topic",
    subject:
      item.subject_area ||
      item.section_name ||
      item.section ||
      "GATE 2027",
    level: item.level || "Intermediate",
    description: item.description || "",
  };
}

function App() {
  // =====================================
  // PAGE NAVIGATION
  // =====================================

  const [mode, setMode] = useState(null);

  // =====================================
  // ROULETTE STATE
  // =====================================

  const [currentTopic, setCurrentTopic] = useState({
    name: "Ready for discovery",
    subject: "ECE ROULETTE",
    level: "Waiting",
    description: "",
  });

  const [isRunning, setIsRunning] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedTopic, setSelectedTopic] = useState(null);
  const [error, setError] = useState("");

  const intervalRef = useRef(null);
  const topicsRef = useRef([]);
  const indexRef = useRef(0);

  const [history, setHistory] = useState([]);

  // =====================================
  // COLLEGE FILTERS
  // =====================================

  const [year, setYear] = useState("");
  const [semester, setSemester] = useState("");
  const [subject, setSubject] = useState("");
  const [unit, setUnit] = useState("");
  const [collegeAnalytics, setCollegeAnalytics] = useState(null);
const [gateAnalytics, setGateAnalytics] = useState(null);
  const [filterOptions, setFilterOptions] = useState({
    years: [],
    semesters: [],
    subjects: [],
    units: [],
  });

  const [filterError, setFilterError] = useState("");

  // =====================================
  // GATE FILTERS
  // =====================================

  const [gateSection, setGateSection] = useState("");
  const [gateSubject, setGateSubject] = useState("");

  const [gateOptions, setGateOptions] = useState({
    sections: [],
    subject_areas: [],
  });

  const [gateFilterError, setGateFilterError] = useState("");

  // =====================================
  // TOPIC COVERAGE STATE
  // =====================================

  const [coverage, setCoverage] = useState({
    total_topics: 0,
    selected_topics: 0,
    remaining_topics: 0,
    completion_percentage: 0,
  });

  const [coverageLoading, setCoverageLoading] = useState(false);
  const [coverageError, setCoverageError] = useState("");

  // =====================================
  // STOP ANIMATION
  // =====================================

  const stopAnimation = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }

    setIsRunning(false);
  };

  // =====================================
  // OPEN DASHBOARD
  // =====================================

  const changeMode = (newMode) => {
    stopAnimation();

    setMode(newMode);
    setSelectedTopic(null);
    setError("");
    setCoverageError("");

    topicsRef.current = [];
    indexRef.current = 0;

    setCurrentTopic({
      name: "Ready for discovery",
      subject:
        newMode === "college"
          ? "COLLEGE ECE SYLLABUS"
          : "GATE 2027 EC SYLLABUS",
      level: "Waiting",
      description: "",
    });
  };

  // =====================================
  // BACK TO HOMEPAGE
  // =====================================

  const goHome = () => {
    stopAnimation();

    setMode(null);
    setSelectedTopic(null);
    setError("");
    setCoverageError("");

    topicsRef.current = [];
    indexRef.current = 0;

    setCurrentTopic({
      name: "Ready for discovery",
      subject: "ECE ROULETTE",
      level: "Waiting",
      description: "",
    });
  };

  // =====================================
  // LOAD COLLEGE FILTERS
  // =====================================

  useEffect(() => {
    if (mode !== "college") return;

    let cancelled = false;

    async function loadCollegeFilters() {
      try {
        setFilterError("");

        const data = await getFilterOptions({
          year: year || null,
          semester: semester || null,
          subject_name: subject || null,
        });

        if (cancelled) return;

        setFilterOptions({
          years: data.years || [],
          semesters: data.semesters || [],
          subjects: data.subjects || [],
          units: data.units || [],
        });
      } catch (err) {
        if (!cancelled) {
          setFilterError(
            err.message || "Could not load college filters."
          );
        }
      }
    }

    loadCollegeFilters();

    return () => {
      cancelled = true;
    };
  }, [mode, year, semester, subject]);
  useEffect(() => {
  if (mode === "college") {
    getCollegeAnalytics()
      .then((data) => setCollegeAnalytics(data))
      .catch((err) => console.error("College analytics:", err));
  }

  if (mode === "gate") {
    getGateAnalytics()
      .then((data) => setGateAnalytics(data))
      .catch((err) => console.error("GATE analytics:", err));
  }
}, [mode]);
  // =====================================
  // LOAD GATE FILTERS
  // =====================================

  useEffect(() => {
    if (mode !== "gate") return;

    let cancelled = false;

    async function loadGateFilters() {
      try {
        setGateFilterError("");

        const data = await getGateFilterOptions();

        if (cancelled) return;

        setGateOptions({
          sections: data.sections || [],
          subject_areas:
            data.subject_areas || data.subjects || [],
        });
      } catch (err) {
        if (!cancelled) {
          setGateFilterError(
            err.message || "Could not load GATE filters."
          );
        }
      }
    }

    loadGateFilters();

    return () => {
      cancelled = true;
    };
  }, [mode]);

  // =====================================
  // LOAD TOPIC COVERAGE
  // =====================================

  useEffect(() => {
    if (!mode) return;

    let cancelled = false;

    async function loadCoverage() {
      try {
        setCoverageLoading(true);
        setCoverageError("");

        let data;

        if (mode === "college") {
          data = await getCollegeCoverage({
            year: year ? Number(year) : null,
            semester: semester ? Number(semester) : null,
            subject_name: subject || null,
            unit_number: unit ? Number(unit) : null,
          });
        } else {
          data = await getGateCoverage({
            section_number: gateSection
              ? Number(gateSection)
              : null,
            subject_area: gateSubject || null,
          });
        }

        if (cancelled) return;

        setCoverage({
          total_topics: data.total_topics || 0,
          selected_topics: data.selected_topics || 0,
          remaining_topics: data.remaining_topics || 0,
          completion_percentage:
            data.completion_percentage || 0,
        });
      } catch (err) {
        if (!cancelled) {
          setCoverageError(
            err.message || "Could not load topic coverage."
          );
        }
      } finally {
        if (!cancelled) {
          setCoverageLoading(false);
        }
      }
    }

    loadCoverage();

    return () => {
      cancelled = true;
    };
  }, [
    mode,
    year,
    semester,
    subject,
    unit,
    gateSection,
    gateSubject,
    history.length,
  ]);

  // =====================================
  // LOAD ACTIVE MODE HISTORY
  // =====================================

  useEffect(() => {
    if (!mode) return;

    let cancelled = false;

    async function loadHistory() {
      try {
        setHistory([]);

        const result =
          mode === "college"
            ? await getHistory()
            : await getGateHistory();

        if (cancelled) return;

        const items = Array.isArray(result)
          ? result
          : result.history || [];

        const formatter =
          mode === "college" ? formatTopic : formatGateTopic;

        setHistory(items.map(formatter));
      } catch (err) {
        if (!cancelled) {
          console.error("History loading failed:", err);
        }
      }
    }

    loadHistory();

    return () => {
      cancelled = true;
    };
  }, [mode]);

  // =====================================
  // CLEAR HISTORY
  // =====================================

  const handleClearHistory = async () => {
    const confirmed = window.confirm(
      `Are you sure you want to clear your ${
        mode === "college" ? "College" : "GATE"
      } selection history?`
    );

    if (!confirmed) return;

    try {
      if (mode === "college") {
        await clearHistory();
      } else {
        await clearGateHistory();
      }

      setHistory([]);
      setSelectedTopic(null);
      setError("");
    } catch (err) {
      setError(err.message || "Could not clear history.");
    }
  };

  // =====================================
  // START ROULETTE
  // =====================================

  const startRoulette = async () => {
    if (isLoading || isRunning || !mode) return;

    setSelectedTopic(null);
    setError("");
    setIsLoading(true);

    try {
      let generatedTopics;

      if (mode === "college") {
        generatedTopics = await generateTopic({
          year: year ? Number(year) : null,
          semester: semester ? Number(semester) : null,
          subject_name: subject || null,
          unit_number: unit ? Number(unit) : null,
        });
      } else {
        generatedTopics = await generateGateTopic({
          section_number: gateSection || null,
          subject_area: gateSubject || null,
        });
      }

      if (!generatedTopics || generatedTopics.length === 0) {
        throw new Error(
          "No new topics available for these filters. Try different filters."
        );
      }

      const formatter =
        mode === "college" ? formatTopic : formatGateTopic;

      const formattedTopics = generatedTopics.map(formatter);

      topicsRef.current = formattedTopics;
      indexRef.current = 0;

      setCurrentTopic(formattedTopics[0]);
      setIsLoading(false);
      setIsRunning(true);

      intervalRef.current = setInterval(() => {
        indexRef.current =
          (indexRef.current + 1) % topicsRef.current.length;

        setCurrentTopic(topicsRef.current[indexRef.current]);
      }, 180);
    } catch (err) {
      setIsLoading(false);
      setError(err.message || "Unable to generate topics.");
    }
  };

  // =====================================
  // STOP AND SELECT
  // =====================================

  const stopRoulette = async () => {
    if (!isRunning) return;

    stopAnimation();

    const chosenTopic = topicsRef.current[indexRef.current];

    if (!chosenTopic) return;

    setSelectedTopic(chosenTopic);
    setCurrentTopic(chosenTopic);

    try {
      if (!chosenTopic.id) {
        throw new Error("Topic ID is missing from the backend response.");
      }

      if (mode === "college") {
        await selectTopic(chosenTopic.id);
      } else {
        await selectGateTopic(chosenTopic.id);
      }

      const updatedHistory =
        mode === "college"
          ? await getHistory()
          : await getGateHistory();

      const items = Array.isArray(updatedHistory)
        ? updatedHistory
        : updatedHistory.history || [];

      const formatter =
        mode === "college" ? formatTopic : formatGateTopic;

      setHistory(items.map(formatter));
    } catch (err) {
      setError(err.message || "Could not save selected topic.");
    }
  };

  // =====================================
  // DISPLAY HELPERS
  // =====================================

  const getSectionNumber = (section) => {
    if (typeof section === "object" && section !== null) {
      return section.section_number ?? section.number ?? "";
    }

    return section;
  };

  const getSectionName = (section) => {
    if (typeof section === "object" && section !== null) {
      return (
        section.section_name ||
        section.name ||
        `Section ${section.section_number}`
      );
    }

    return `Section ${section}`;
  };

  const getSubjectName = (item) => {
    if (typeof item === "object" && item !== null) {
      return (
        item.subject_area ||
        item.name ||
        item.subject_name ||
        ""
      );
    }

    return item;
  };

  // =====================================
  // TOPIC COVERAGE PANEL
  // =====================================

  const coveragePanel = (
    <section className="roulette-card coverage-panel">
      <div className="card-top">
        <span>YOUR TOPIC COVERAGE</span>

        <span className="live-tag">
          {mode === "college" ? "COLLEGE PROGRESS" : "GATE PROGRESS"}
        </span>
      </div>

      {coverageLoading ? (
        <p className="topic-description">
          Loading your topic coverage...
        </p>
      ) : coverageError ? (
        <p className="error-message">{coverageError}</p>
      ) : (
        <>
          <div className="coverage-heading">
            <div>
              <h2>Learning Progress</h2>
              <p>
                Track the topics you have explored in this syllabus.
              </p>
            </div>

            <div className="coverage-percentage">
              {coverage.completion_percentage}%
            </div>
          </div>

          <div className="coverage-progress-track">
            <div
              className="coverage-progress-fill"
              style={{
                width: `${Math.min(
                  100,
                  Math.max(0, coverage.completion_percentage)
                )}%`,
              }}
            />
          </div>

          <div className="coverage-stats">
            <div className="coverage-stat">
              <div className="coverage-stat-icon">
                <Layers size={20} />
              </div>

              <div>
                <span>Total Topics</span>
                <strong>{coverage.total_topics}</strong>
              </div>
            </div>

            <div className="coverage-stat">
              <div className="coverage-stat-icon">
                <CheckCircle2 size={20} />
              </div>

              <div>
                <span>Completed</span>
                <strong>{coverage.selected_topics}</strong>
              </div>
            </div>

            <div className="coverage-stat">
              <div className="coverage-stat-icon">
                <Target size={20} />
              </div>

              <div>
                <span>Remaining</span>
                <strong>{coverage.remaining_topics}</strong>
              </div>
            </div>
          </div>

          <p className="coverage-note">
            {coverage.total_topics === 0
              ? "No topics found for the selected filters."
              : coverage.remaining_topics === 0
              ? "Excellent! You have explored every topic in this selection."
              : `${coverage.remaining_topics} topics left to explore. Keep learning!`}
          </p>
        </>
      )}
    </section>
  );

  // =====================================
  // HOMEPAGE
  // =====================================

  if (!mode) {
    return (
      <main className="app">
        <div className="ambient ambient-one"></div>
        <div className="ambient ambient-two"></div>

        <nav className="navbar">
          <div className="brand">
            <div className="brand-icon">
              <Cpu size={22} />
            </div>

            <span>
              ECE<span className="brand-light">ROULETTE</span>
            </span>
          </div>

          <div className="nav-status">
            <span className="status-dot"></span>
            LEARNING PLATFORM
          </div>
        </nav>

        <section className="hero">
          <div className="eyebrow">
            <Zap size={14} />
            ECE KNOWLEDGE DISCOVERY PLATFORM
          </div>

          <h1>
            Spin Your <span>Next Discovery.</span>
          </h1>

          <p>
            Choose your learning path and discover a new
            electronics concept with every spin.
          </p>
        </section>

        <section className="roulette-card mode-panel">
          <div className="card-top">
            <span>CHOOSE YOUR LEARNING MODE</span>
            <span className="live-tag">TWO LEARNING PATHS</span>
          </div>

          <div className="mode-selector">
            <button
              className="mode-btn"
              onClick={() => changeMode("college")}
            >
              <GraduationCap size={24} />

              <span>
                <strong>College Mode</strong>
                <small>Your College ECE Syllabus</small>
              </span>

              <span className="mode-arrow">→</span>
            </button>

            <button
              className="mode-btn"
              onClick={() => changeMode("gate")}
            >
              <Radio size={24} />

              <span>
                <strong>GATE 2027</strong>
                <small>Electronics and Communication (EC)</small>
              </span>

              <span className="mode-arrow">→</span>
            </button>
          </div>
        </section>

        <footer>
          ECE ROULETTE <span>•</span> EXPLORE. LEARN. DISCOVER.
        </footer>
      </main>
    );
  }

  // =====================================
  // GATE FILTER PANEL
  // =====================================

  const gateFiltersPanel = (
    <section className="roulette-card filters-panel">
      <div className="card-top">
        <span>PERSONALIZE YOUR GATE PREPARATION</span>
        <span className="live-tag">GATE 2027 FILTERS</span>
      </div>

      <div
        className="gate-filter-grid"
        style={{
          display: "flex",
          flexDirection: "column",
          gap: "22px",
          width: "100%",
          marginTop: "25px",
        }}
      >
        <label
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "10px",
            width: "100%",
          }}
        >
          GATE Section

          <select
            value={gateSection}
            onChange={(e) => {
              setGateSection(e.target.value);
              setGateSubject("");
            }}
          >
            <option value="">All GATE Sections</option>

            {gateOptions.sections.map((section, index) => {
              const number = getSectionNumber(section);

              return (
                <option key={index} value={number}>
                  {getSectionName(section)}
                </option>
              );
            })}
          </select>
        </label>

        <label
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "10px",
            width: "100%",
          }}
        >
          Subject Area

          <select
            value={gateSubject}
            onChange={(e) => setGateSubject(e.target.value)}
          >
            <option value="">All Subject Areas</option>

            {gateOptions.subject_areas.map((item, index) => {
              const name = getSubjectName(item);

              return (
                <option key={index} value={name}>
                  {name}
                </option>
              );
            })}
          </select>
        </label>
      </div>

      {gateFilterError && (
        <p className="error-message">{gateFilterError}</p>
      )}

      <p className="topic-description">
        Based on the GATE 2027 Electronics and Communication syllabus.
      </p>
    </section>
  );

  // =====================================
  // ROULETTE CARD
  // =====================================

  const roulettePanel = (
    <section className="roulette-card">
      <div className="card-top">
        <span>
          {mode === "college"
            ? "YOUR NEXT COLLEGE ECE CONCEPT"
            : "YOUR NEXT GATE 2027 EC CONCEPT"}
        </span>

        <span className={isRunning ? "live-tag active" : "live-tag"}>
          <span className="live-dot"></span>

          {isLoading
            ? "GENERATING"
            : isRunning
            ? "SPINNING"
            : selectedTopic
            ? "SELECTED"
            : "READY"}
        </span>
      </div>

      <div className="topic-display">
        <div className="topic-decoration">
          <CircuitBoard size={32} />
        </div>

        <div className="topic-category">
          {currentTopic.subject}
        </div>

        <h2
          key={currentTopic.name}
          className={isRunning ? "topic-name spinning" : "topic-name"}
        >
          {currentTopic.name}
        </h2>

        <div className="topic-level">
          {currentTopic.level} LEVEL
        </div>

        {selectedTopic?.description && (
          <p className="topic-description">
            {selectedTopic.description}
          </p>
        )}
      </div>

      <div className="controls">
        {!isRunning ? (
          <button
            className="start-btn"
            onClick={startRoulette}
            disabled={isLoading}
          >
            <Play size={19} fill="currentColor" />
            {isLoading ? "GENERATING TOPICS..." : "START ROULETTE"}
          </button>
        ) : (
          <button className="stop-btn" onClick={stopRoulette}>
            <Pause size={19} fill="currentColor" />
            STOP & SELECT
          </button>
        )}

        <p>
          {isLoading
            ? "Finding fresh topics from your syllabus..."
            : isRunning
            ? "Let the concepts spin..."
            : "Choose your filters and press start."}
        </p>

        {error && <p className="error-message">{error}</p>}
      </div>

      {selectedTopic && (
        <div className="selected-message">
          <Zap size={16} />
          {mode === "college"
            ? "Your college learning mission is selected!"
            : "Your GATE preparation topic is selected!"}
        </div>
      )}
    </section>
  );

  // =====================================
  // COLLEGE FILTER PANEL
  // =====================================

  const collegeFiltersPanel = (
    <section className="roulette-card filters-panel">
      <div className="card-top">
        <span>PERSONALIZE YOUR COLLEGE LEARNING</span>
        <span className="live-tag">COLLEGE FILTERS</span>
      </div>

      <div className="filter-grid">
        <label>
          Academic Year

          <select
            value={year}
            onChange={(e) => {
              setYear(e.target.value);
              setSemester("");
              setSubject("");
              setUnit("");
            }}
          >
            <option value="">All Years</option>

            {filterOptions.years.map((y) => (
              <option key={y} value={y}>
                {y}
                {y === 1
                  ? "st"
                  : y === 2
                  ? "nd"
                  : y === 3
                  ? "rd"
                  : "th"}{" "}
                Year
              </option>
            ))}
          </select>
        </label>

        <label>
          Semester

          <select
            value={semester}
            onChange={(e) => {
              setSemester(e.target.value);
              setSubject("");
              setUnit("");
            }}
          >
            <option value="">All Semesters</option>

            {filterOptions.semesters.map((s) => (
              <option key={s} value={s}>
                Semester {s}
              </option>
            ))}
          </select>
        </label>

        <label>
          Subject

          <select
            value={subject}
            onChange={(e) => {
              setSubject(e.target.value);
              setUnit("");
            }}
          >
            <option value="">All Subjects</option>

            {filterOptions.subjects.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>

        <label>
          Unit

          <select
            value={unit}
            onChange={(e) => setUnit(e.target.value)}
          >
            <option value="">All Units</option>

            {filterOptions.units.map((u) => (
              <option key={u} value={u}>
                Unit {u}
              </option>
            ))}
          </select>
        </label>
      </div>

      {filterError && (
        <p className="error-message">{filterError}</p>
      )}
    </section>
  );

  // =====================================
  // DASHBOARD
  // =====================================

  return (
    <main className="app">
      <div className="ambient ambient-one"></div>
      <div className="ambient ambient-two"></div>

      <nav className="navbar">
        <div className="brand">
          <div className="brand-icon">
            <Cpu size={22} />
          </div>

          <span>
            ECE<span className="brand-light">ROULETTE</span>
          </span>
        </div>

        <div className="nav-status">
          <span className="status-dot"></span>
          {mode === "college" ? "COLLEGE MODE" : "GATE 2027 MODE"}
        </div>
      </nav>

      <button className="back-home-btn" onClick={goHome}>
        <ArrowLeft size={17} />
        Back to Home
      </button>

      <section className="hero">
        <div className="eyebrow">
          {mode === "college" ? (
            <BookOpen size={14} />
          ) : (
            <Radio size={14} />
          )}

          {mode === "college"
            ? "COLLEGE ECE LEARNING DASHBOARD"
            : "GATE 2027 EC PREPARATION DASHBOARD"}
        </div>

        <h1>
          {mode === "college" ? (
            <>
              Explore Your <span>ECE Syllabus.</span>
            </>
          ) : (
            <>
              Prepare for <span>GATE 2027.</span>
            </>
          )}
        </h1>

        <p>
          {mode === "college"
            ? "Discover concepts from your college syllabus, one spin at a time."
            : "Explore the GATE Electronics and Communication syllabus, one topic at a time."}
        </p>
      </section>

      {/* GATE: FILTERS FIRST */}

      {mode === "gate" && (
        <>
          {gateFiltersPanel}
          {coveragePanel}
          {roulettePanel}
        </>
      )}

      {/* COLLEGE: ROULETTE FIRST */}

      {mode === "college" && (
        <>
          {roulettePanel}
          {collegeFiltersPanel}
          {coveragePanel}
        </>
      )}

      {/* INFORMATION CARDS */}

      <section className="bottom-grid">
        <div className="info-card">
          <div className="info-icon">
            <BookOpen size={20} />
          </div>

          <div>
            <h3>Today's Mission</h3>
            <p>
              {selectedTopic
                ? selectedTopic.name
                : "Waiting for your selection..."}
            </p>
          </div>
        </div>

        <div className="info-card">
          <div className="info-icon">
            <Radio size={20} />
          </div>

          <div>
            <h3>Topics Explored</h3>
            <p>{history.length} topics selected</p>
          </div>
        </div>
      </section>
      {/* STUDY PROGRESS DASHBOARD */}
<section className="analytics-section">
  <div className="section-heading">
    <h2>Study Progress Dashboard</h2>
    <p>Track your syllabus completion</p>
  </div>

  {mode === "college" && collegeAnalytics && (
    <div className="analytics-grid">
      {collegeAnalytics.subjects?.map((item, index) => (
        <div className="analytics-card" key={index}>
          <h3>{item.subject_name}</h3>
          <div className="progress-track">
            <div
              className="progress-fill"
              style={{ width: `${item.completion_percentage}%` }}
            />
          </div>
          <p>
            {item.selected_topics} / {item.total_topics} topics completed
          </p>
          <span>{item.completion_percentage}% complete</span>
        </div>
      ))}
    </div>
  )}

  {mode === "gate" && gateAnalytics && (
    <div className="analytics-grid">
      {gateAnalytics.subjects?.map((item, index) => (
        <div className="analytics-card" key={index}>
          <h3>{item.subject_area}</h3>
          <div className="progress-track">
            <div
              className="progress-fill"
              style={{ width: `${item.completion_percentage}%` }}
            />
          </div>
          <p>
            {item.selected_topics} / {item.total_topics} topics completed
          </p>
          <span>{item.completion_percentage}% complete</span>
        </div>
      ))}
    </div>
  )}
</section>

      {/* RECENT HISTORY */}

      <section className="history-section">
        <div className="section-heading">
          <div>
            <span>
              {mode === "college"
                ? "YOUR COLLEGE JOURNEY"
                : "YOUR GATE PREPARATION JOURNEY"}
            </span>

            <h2>Recent Selections</h2>
          </div>

          {history.length > 0 && (
            <button
              className="clear-history-btn"
              onClick={handleClearHistory}
            >
              Clear History
            </button>
          )}
        </div>

        {history.length > 0 ? (
          <div className="history-list">
            {history.map((topic, index) => (
              <div
                className="history-item"
                key={topic.id || `${topic.name}-${index}`}
              >
                <span className="history-number">
                  {String(index + 1).padStart(2, "0")}
                </span>

                <div>
                  <strong>{topic.name}</strong>
                  <small>{topic.subject}</small>
                </div>

                <span className="history-level">
                  {topic.level}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="topic-description">
            No topics selected yet. Start the roulette to begin your journey.
          </p>
        )}
      </section>

      <footer>
        ECE ROULETTE <span>•</span>{" "}
        {mode === "college" ? "COLLEGE SYLLABUS" : "GATE 2027 EC"}
      </footer>
    </main>
  );
}

export default App;
