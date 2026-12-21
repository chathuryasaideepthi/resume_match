
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import Navbar from "../components/Navbar";
import "../index.css";

function RecruiterDashboard() {
  const navigate = useNavigate();

  // Search states
  const [searchQuery, setSearchQuery] = useState("");
  const [skills, setSkills] = useState("");
  const [minExperience, setMinExperience] = useState("");
  const [location, setLocation] = useState("");

  // Result states
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [expandedCandidate, setExpandedCandidate] = useState(null);

  // Search candidates
  const handleSearch = async (e) => {
    e.preventDefault();

    if (!searchQuery.trim()) {
      setError("Please enter skills or job requirements.");
      return;
    }

    if (
      minExperience !== "" &&
      (Number(minExperience) < 0 || Number(minExperience) > 50)
    ) {
      setError("Experience must be between 0 and 50 years.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setMessage("");
      setResults([]);
      setExpandedCandidate(null);

      const response = await api.post("/search/resumes", {
        query: searchQuery.trim(),

        skills: skills
          .split(",")
          .map((skill) => skill.trim())
          .filter(Boolean),

        min_experience:
          minExperience === "" ? null : Number(minExperience),

        location: location.trim() || null,
      });

      setResults(response.data.results || []);

      setMessage(
        response.data.total_candidates
          ? `${response.data.total_candidates} matching candidate(s) found.`
          : "No matching candidates found."
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to search resumes. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  // Download resume
  const handleDownload = async (resumeId) => {
    try {
      const response = await api.get(
        `/resumes/${resumeId}/download`,
        {
          responseType: "blob",
        }
      );

      const url = window.URL.createObjectURL(
        new Blob([response.data])
      );

      const link = document.createElement("a");
      link.href = url;
      link.download = `resume_${resumeId}.pdf`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError("Unable to download resume.");
    }
  };

  // Logout
  const handleLogout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/login");
  };

  // Match label
  const getMatchLabel = (score) => {
    if (score >= 80) return "Highly Relevant";
    if (score >= 60) return "Good Match";
    if (score >= 40) return "Moderate Match";
    return "Relevant";
  };

  // Show / hide AI analysis
  const toggleAnalysis = (resumeId) => {
    setExpandedCandidate(
      expandedCandidate === resumeId ? null : resumeId
    );
  };

  return (
    <div className="recruiter-dashboard">
      <Navbar />

      <div className="recruiter-container">

        {/* Dashboard Header */}
        <div className="recruiter-header">
          <div>
            <p className="dashboard-label">
              RECRUITER WORKSPACE
            </p>

            <h1>Recruiter Dashboard</h1>

            <p>
              Find suitable candidates by searching their skills
              and experience.
            </p>
          </div>

          <button
            className="logout-btn"
            onClick={handleLogout}
          >
            Logout
          </button>
        </div>

        {/* Search Section */}
        <div className="search-card">
          <h2>Search Resumes</h2>

          <p>
            Enter job requirements and apply filters to find
            relevant candidates.
          </p>

          <form
            onSubmit={handleSearch}
            className="resume-search-form"
          >
            {/* Main Search */}
            <input
              type="text"
              placeholder="Example: Backend Developer, Python Developer"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />

            {/* Search Filters */}
            <div className="search-filters">

              <div className="filter-group">
                <label>Required Skills</label>

                <input
                  type="text"
                  placeholder="Python, React, SQL"
                  value={skills}
                  onChange={(e) => setSkills(e.target.value)}
                />

                <small>
                  Separate multiple skills with commas.
                </small>
              </div>

              <div className="filter-group">
                <label>Minimum Experience (Years)</label>

                <input
                  type="number"
                  min="0"
                  max="50"
                  step="0.5"
                  placeholder="Example: 2"
                  value={minExperience}
                  onChange={(e) =>
                    setMinExperience(e.target.value)
                  }
                />
              </div>

              <div className="filter-group">
                <label>Location</label>

                <input
                  type="text"
                  placeholder="Example: Hyderabad"
                  value={location}
                  onChange={(e) =>
                    setLocation(e.target.value)
                  }
                />
              </div>

            </div>

            <button type="submit" disabled={loading}>
              {loading ? "Searching..." : "Search Candidates"}
            </button>
          </form>

          {error && (
            <p className="error-message">{error}</p>
          )}

          {message && (
            <p className="success-message">{message}</p>
          )}
        </div>

        {/* Candidate Results */}
        <div className="results-section">
          <h2>Matching Candidates</h2>

          {loading && (
            <p>Searching for matching candidates...</p>
          )}

          {results.length === 0 && !loading && (
            <div className="empty-results">
              <h3>No search results yet</h3>

              <p>
                Enter your requirements above to find matching
                candidates.
              </p>
            </div>
          )}

          <div className="candidate-results">

            {results.map((candidate, index) => {
              const score = Number(candidate.similarity_score);
              const hasScore = Number.isFinite(score);

              return (
                <div
                  className="candidate-card"
                  key={
                    candidate.resume_id ||
                    candidate.id ||
                    index
                  }
                >
                  {/* Candidate Header */}
                  <div className="candidate-card-header">
                    <div>
                      <h3>
                        {candidate.candidate_name ||
                          candidate.name ||
                          `Candidate ${index + 1}`}
                      </h3>

                      <p>
                        {candidate.candidate_email ||
                          "Email not available"}
                      </p>
                    </div>

                    <div className="match-info">
                      <span className="match-score">
                        {hasScore
                          ? `${score.toFixed(1)}%`
                          : "N/A"}
                      </span>

                      <span className="match-label">
                        {hasScore
                          ? getMatchLabel(score)
                          : "Score unavailable"}
                      </span>
                    </div>
                  </div>

                  {/* Candidate Details */}
                  <div className="candidate-details">
                    <p>
                      <strong>Location:</strong>{" "}
                      {candidate.location || "Not available"}
                    </p>

                    <p>
                      <strong>Experience:</strong>{" "}
                      {candidate.experience_years ??
                        "Not available"}
                      {candidate.experience_years != null
                        ? " years"
                        : ""}
                    </p>

                    <p>
                      <strong>Matched Section:</strong>{" "}
                      {candidate.section_name || "Resume"}
                    </p>

                    <p>
                      <strong>Relevant Content:</strong>
                    </p>

                    <p className="chunk-text">
                      {candidate.chunk_text ||
                        "No preview available."}
                    </p>
                  </div>

                  {/* Download Resume */}
                  <button
                    className="download-btn"
                    onClick={() =>
                      handleDownload(candidate.resume_id)
                    }
                    disabled={!candidate.resume_id}
                  >
                    Download Resume
                  </button>

                  {/* AI Analysis Button */}
                  <button
                    className="analysis-btn"
                    onClick={() =>
                      toggleAnalysis(candidate.resume_id)
                    }
                  >
                    {expandedCandidate === candidate.resume_id
                      ? "Hide AI Analysis"
                      : "View AI Analysis"}
                  </button>

                  {/* AI Analysis */}
                  {expandedCandidate ===
                    candidate.resume_id && (
                    <div className="ai-analysis">
                      <h3>AI Candidate Analysis</h3>

                      {candidate.ai_explanation ? (
                        <p>
                          {candidate.ai_explanation}
                        </p>
                      ) : (
                        <p>
                          AI analysis is not available for
                          this candidate.
                        </p>
                      )}
                    </div>
                  )}

                </div>
              );
            })}

          </div>
        </div>

      </div>
    </div>
  );
}

export default RecruiterDashboard;
