
import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import Navbar from "../components/Navbar";
import "../index.css";

function RecruiterDashboard() {
  const navigate = useNavigate();

  const [searchQuery, setSearchQuery] = useState("");
  const [skills, setSkills] = useState("");
  const [minExperience, setMinExperience] = useState("");
  const [location, setLocation] = useState("");

  // Recruiter-defined result limit
  const [resultLimit, setResultLimit] = useState(10);

  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [expandedCandidate, setExpandedCandidate] = useState(null);
  const [downloadingResume, setDownloadingResume] = useState(null);

  // Resume preview states
  const [previewUrls, setPreviewUrls] = useState({});
  const [previewLoading, setPreviewLoading] = useState(null);
  const [expandedPreview, setExpandedPreview] = useState(null);

  const previewUrlsRef = useRef({});

  useEffect(() => {
    return () => {
      Object.values(previewUrlsRef.current).forEach((url) => {
        URL.revokeObjectURL(url);
      });
    };
  }, []);

  // Search candidates
  const handleSearch = async (e) => {
    e.preventDefault();

    if (!searchQuery.trim()) {
      setError("Please enter skills or job requirements.");
      return;
    }

    if (
      !Number.isInteger(Number(resultLimit)) ||
      Number(resultLimit) < 1 ||
      resultLimit === ""
    ) {
      setError("Please enter a valid number of resumes.");
      return;
    }

    if (
      minExperience !== "" &&
      (Number(minExperience) < 0 ||
        Number(minExperience) > 50)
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
      setExpandedPreview(null);

      const response = await api.post("/search/resumes", {
        query: searchQuery.trim(),

        skills: skills
          .split(",")
          .map((skill) => skill.trim())
          .filter(Boolean),

        min_experience:
          minExperience === "" ? null : Number(minExperience),

        location: location.trim() || null,

        limit: Number(resultLimit),
      });

      const candidates = response.data.results || [];

      setResults(candidates);

      if (candidates.length > 0) {
        const aiMessage =
          Number(resultLimit) <= 50
            ? "AI explanations included."
            : "AI explanations skipped for large search.";

        setMessage(
          `${candidates.length} matching candidate(s) found. ${aiMessage}`
        );
      } else {
        setMessage("No matching candidates found.");
      }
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
      setError("");
      setDownloadingResume(resumeId);

      const response = await api.get(
        `/resumes/${resumeId}/download`,
        {
          responseType: "blob",
        }
      );

      const blob = response.data;

      if (blob.type.includes("application/json")) {
        const errorText = await blob.text();
        const errorData = JSON.parse(errorText);

        throw new Error(
          errorData.detail || "Resume file is unavailable."
        );
      }

      const url = window.URL.createObjectURL(blob);

      const link = document.createElement("a");
      link.href = url;
      link.download = `resume_${resumeId}`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      setTimeout(() => {
        window.URL.revokeObjectURL(url);
      }, 1000);
    } catch (err) {
      setError(
        err.message || "Unable to download resume."
      );
    } finally {
      setDownloadingResume(null);
    }
  };

  // Preview resume
  const handlePreview = async (resumeId) => {
    if (previewUrls[resumeId]) {
      setExpandedPreview(
        expandedPreview === resumeId ? null : resumeId
      );
      return;
    }

    try {
      setError("");
      setPreviewLoading(resumeId);

      const response = await api.get(
        `/resumes/${resumeId}/preview`,
        {
          responseType: "blob",
        }
      );

      const blob = response.data;

      if (blob.type.includes("application/json")) {
        const errorText = await blob.text();
        const errorData = JSON.parse(errorText);

        throw new Error(
          errorData.detail || "Unable to preview resume."
        );
      }

      const url = URL.createObjectURL(blob);

      previewUrlsRef.current[resumeId] = url;

      setPreviewUrls((prev) => ({
        ...prev,
        [resumeId]: url,
      }));

      setExpandedPreview(resumeId);
    } catch (err) {
      setError(
        err.message || "Unable to preview this resume."
      );
    } finally {
      setPreviewLoading(null);
    }
  };

  // Logout
  const handleLogout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/login");
  };

  // Toggle AI analysis
  const toggleAnalysis = (resumeId) => {
    setExpandedCandidate(
      expandedCandidate === resumeId ? null : resumeId
    );
  };

  // Calculate normalized RRF scores
  const maxRrfScore =
    results.length > 0
      ? Math.max(
          ...results.map(
            (candidate) => Number(candidate.rrf_score) || 0
          )
        )
      : 0;

  // AI explanations are available only for requests <= 50
  const showAIAnalysis = Number(resultLimit) <= 50;

  return (
    <div className="recruiter-dashboard">
      <Navbar />

      <div className="recruiter-container">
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
            <input
              type="text"
              placeholder="Example: Backend Developer, Python Developer"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />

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
                  onChange={(e) => setLocation(e.target.value)}
                />
              </div>

              {/* Recruiter-defined result limit */}
              <div className="filter-group">
                <label>Number of Resumes</label>

                <input
                  type="number"
                  min="1"
                  step="1"
                  placeholder="Example: 500"
                  value={resultLimit}
                  onChange={(e) =>
                    setResultLimit(e.target.value)
                  }
                />

                <small>
                  Enter the number of candidates you want.
                  AI explanations are generated only for 50 or fewer.
                </small>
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

        <div className="results-section">
          <h2>
            Matching Candidates ({results.length})
          </h2>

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
              const rrfScore =
                Number(candidate.rrf_score) || 0;

              const matchPercentage =
                maxRrfScore > 0
                  ? (rrfScore / maxRrfScore) * 100
                  : 0;

              return (
                <div
                  className="candidate-card"
                  key={
                    candidate.resume_id ||
                    candidate.candidate_id ||
                    index
                  }
                >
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
                        {matchPercentage.toFixed(1)}%
                      </span>

                      <span className="match-label">
                        Overall Match Score
                      </span>
                    </div>
                  </div>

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
                      <strong>Skills:</strong>{" "}
                      {candidate.skills?.length
                        ? candidate.skills.join(", ")
                        : "Not available"}
                    </p>
                  </div>

                  {/* Resume Preview */}
                  <div className="resume-preview-section">
                    <h3>Resume Preview</h3>

                    <button
                      className="preview-btn"
                      onClick={() =>
                        handlePreview(candidate.resume_id)
                      }
                      disabled={
                        !candidate.resume_id ||
                        previewLoading === candidate.resume_id
                      }
                    >
                      {previewLoading === candidate.resume_id
                        ? "Loading Preview..."
                        : expandedPreview === candidate.resume_id
                        ? "Hide Resume"
                        : "View Resume"}
                    </button>

                    {expandedPreview === candidate.resume_id &&
                      previewUrls[candidate.resume_id] && (
                        <div className="resume-preview-container">
                          <iframe
                            src={previewUrls[candidate.resume_id]}
                            title={`Resume Preview ${candidate.resume_id}`}
                            className="resume-preview-frame"
                          />
                        </div>
                      )}
                  </div>

                  {/* Download Resume */}
                  <button
                    className="download-btn"
                    onClick={() =>
                      handleDownload(candidate.resume_id)
                    }
                    disabled={
                      !candidate.resume_id ||
                      downloadingResume === candidate.resume_id
                    }
                  >
                    {downloadingResume === candidate.resume_id
                      ? "Downloading..."
                      : "Download Resume"}
                  </button>

                  {/* AI Analysis: only for requests <= 50 */}
                  {showAIAnalysis && (
                    <>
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

                      {expandedCandidate === candidate.resume_id && (
                        <div className="ai-analysis">
                          <h3>AI Candidate Analysis</h3>

                          {candidate.ai_explanation ? (
                            <p>{candidate.ai_explanation}</p>
                          ) : (
                            <p>
                              AI analysis is not available for
                              this candidate.
                            </p>
                          )}
                        </div>
                      )}
                    </>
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
