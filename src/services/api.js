
const API_URL = "http://127.0.0.1:8002";

// ==================================================
// COLLEGE MODE API
// ==================================================

export async function generateTopic(filters = {}) {
  const response = await fetch(`${API_URL}/generate-topic`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      year: filters.year ?? null,
      semester: filters.semester ?? null,
      subject_name: filters.subject_name ?? null,
      unit_number: filters.unit_number ?? null,
    }),
  });

  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Topic generation failed");

  return data.topics || [];
}

export async function selectTopic(topicId) {
  const response = await fetch(`${API_URL}/select-topic`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic_id: topicId }),
  });

  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Topic selection failed");

  return data;
}

export async function getHistory() {
  const response = await fetch(`${API_URL}/history`);
  const data = await response.json();

  if (!response.ok) throw new Error(data.detail || "Could not load history");

  return data.history || [];
}

export async function clearHistory() {
  const response = await fetch(`${API_URL}/history`, {
    method: "DELETE",
  });

  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Could not clear history");

  return data;
}

export async function getFilterOptions(filters = {}) {
  const params = new URLSearchParams();

  if (filters.year) params.append("year", filters.year);
  if (filters.semester) params.append("semester", filters.semester);
  if (filters.subject_name) params.append("subject_name", filters.subject_name);

  const response = await fetch(
    `${API_URL}/filter-options?${params.toString()}`
  );

  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Could not load filter options");

  return {
    years: data.years || [],
    semesters: data.semesters || [],
    subjects: data.subjects || [],
    units: data.units || [],
  };
}

// ==================================================
// GATE 2027 MODE API
// ==================================================

export async function generateGateTopic(filters = {}) {
  const response = await fetch(`${API_URL}/gate/generate-topic`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      section_number: filters.section_number
        ? Number(filters.section_number)
        : null,
      subject_area: filters.subject_area || null,
    }),
  });

  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "GATE topic generation failed");

  return data.topics || [];
}

export async function selectGateTopic(topicId) {
  const response = await fetch(`${API_URL}/gate/select-topic`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic_id: topicId }),
  });

  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "GATE topic selection failed");

  return data;
}

export async function getGateHistory() {
  const response = await fetch(`${API_URL}/gate/history`);
  const data = await response.json();

  if (!response.ok) throw new Error(data.detail || "Could not load GATE history");

  return data.history || [];
}

export async function clearGateHistory() {
  const response = await fetch(`${API_URL}/gate/history`, {
    method: "DELETE",
  });

  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Could not clear GATE history");

  return data;
}

export async function getGateFilterOptions() {
  const response = await fetch(`${API_URL}/gate/filter-options`);
  const data = await response.json();

  if (!response.ok) throw new Error(data.detail || "Could not load GATE filters");

  return {
    sections: data.sections || [],
    subject_areas: data.subjects || [],
  };
}

// ==================================================
// TOPIC COVERAGE API
// ==================================================

export async function getCollegeCoverage(filters = {}) {
  const params = new URLSearchParams();

  if (filters.year != null) params.append("year", filters.year);
  if (filters.semester != null) params.append("semester", filters.semester);
  if (filters.subject_name) params.append("subject_name", filters.subject_name);
  if (filters.unit_number != null) params.append("unit_number", filters.unit_number);

  const response = await fetch(`${API_URL}/coverage?${params.toString()}`);
  if (!response.ok) throw new Error("Failed to load College topic coverage");

  return response.json();
}

export async function getGateCoverage(filters = {}) {
  const params = new URLSearchParams();

  if (filters.section_number != null) {
    params.append("section_number", filters.section_number);
  }

  if (filters.subject_area) {
    params.append("subject_area", filters.subject_area);
  }

  const response = await fetch(`${API_URL}/gate/coverage?${params.toString()}`);
  if (!response.ok) throw new Error("Failed to load GATE topic coverage");

  return response.json();
}

// ==================================================
// DETAILED STUDY ANALYTICS API
// ==================================================

export async function getCollegeAnalytics() {
  const response = await fetch(`${API_URL}/analytics/college`);

  if (!response.ok) {
    throw new Error("Failed to load College analytics");
  }

  return response.json();
}

export async function getGateAnalytics() {
  const response = await fetch(`${API_URL}/analytics/gate`);

  if (!response.ok) {
    throw new Error("Failed to load GATE analytics");
  }

  return response.json();
}
