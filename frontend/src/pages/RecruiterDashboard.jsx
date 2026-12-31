
import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import Navbar from "../components/Navbar";
import "../index.css";

const RRF_K = 60;

function RecruiterDashboard() {
  const navigate = useNavigate();

  const [searchQuery, setSearchQuery] = useState("");
  const [skills, setSkills] = useState("");
  const [minExperience, setMinExperience] = useState("");
  const [location, setLocation] = useState("");

  const [resultLimit, setResultLimit] = useState("10");

  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [hasSearched, setHasSearched] = useState(false);

  const [downloadingResume, setDownloadingResume] = useState(null);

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

  // Relevance score fallback for searches without selected skills.
  // The backend's no-skills branch still returns the original RRF response.
  const calculateRelevanceScore = (rrfScore) => {
    const maximumRrfScore = 2 / (RRF_K + 1);

    if (!rrfScore || rrfScore <= 0) {
      return 0;
    }

    return Math.min(
      100,
      (rrfScore / maximumRrfScore) * 100
    );
  };

  // Get the final score calculated by the backend.
  // Use relevance score only when the backend does not return
  // final_match_score (searches without selected skills).
  const getFinalMatchScore = (candidate) => {
    const backendScore = Number(candidate.final_match_score);

    if (Number.isFinite(backendScore)) {
      return backendScore;
    }

    return calculateRelevanceScore(
      Number(candidate.rrf_score) || 0
    );
  };

  // Search resumes
  const searchCandidates = async () => {
    try {
      setLoading(true);
      setError("");
      setMessage("");
      setResults([]);
      setHasSearched(false);

      setExpandedPreview(null);

      const selectedSkills = skills
        .split(",")
        .map((skill) => skill.trim())
        .filter(Boolean);

      const response = await api.post("/search/resumes", {
        query: searchQuery.trim(),

        skills: selectedSkills,

        min_experience:
          minExperience === "" ? null : Number(minExperience),

        location: location.trim() || null,

        // Backend retrieves and ranks only the requested number.
        limit: Number(resultLimit),

        offset: 0,
      });

      const candidates = response.data.results || [];

      // Backend already returns results in final ranking order.
      // Do not calculate scores, sort, or slice in the frontend.
      setResults(candidates);
      setHasSearched(true);

      if (candidates.length > 0) {
        setMessage(
          `${candidates.length} resume(s) retrieved successfully.`
        );
      } else {
        setMessage("No matching resumes found.");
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

  // Start a new search
  const handleSearch = async (e) => {
    e.preventDefault();

    if (!searchQuery.trim()) {
      setError("Please enter job requirements.");
      return;
    }

    if (
      resultLimit === "" ||
      !Number.isInteger(Number(resultLimit)) ||
      Number(resultLimit) < 1 ||
      Number(resultLimit) > 500
    ) {
      setError(
        "Enter a valid number of resumes between 1 and 500."
      );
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

    await searchCandidates();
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

              <div className="filter-group">
                <label>Number of Resumes to Retrieve</label>

                <input
                  type="number"
                  min="1"
                  max="500"
                  step="1"
                  placeholder="Example: 25"
                  value={resultLimit}
                  onChange={(e) =>
                    setResultLimit(e.target.value)
                  }
                />

                <small>
                  Maximum 500 resumes.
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
            Retrieved Resumes ({results.length})
          </h2>

          {loading && (
            <p>Searching and ranking resumes...</p>
          )}

          {hasSearched &&
            results.length === 0 &&
            !loading && (
              <div className="empty-results">
                <h3>No matching resumes found</h3>

                <p>
                  Try changing your search requirements or filters.
                </p>
              </div>
            )}

          {!hasSearched && !loading && (
            <div className="empty-results">
              <h3>No search results yet</h3>

              <p>
                Enter your requirements above to find matching
                resumes.
              </p>
            </div>
          )}

          <div className="candidate-results">
            {results.map((candidate, index) => {
              const matchedSkills =
                candidate.matched_skills || [];

              const finalMatchScore =
                getFinalMatchScore(candidate);

              return (
                <div
                  className="candidate-card"
                  key={candidate.resume_id}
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
                        {finalMatchScore.toFixed(1)}%
                      </span>

                      <span className="match-label">
                        Final Match Score
                      </span>
                    </div>
                  </div>

                  {/* Matched Skills */}
                  {matchedSkills.length > 0 && (
                    <div className="skill-match-section">
                      <h4>Matched Skills</h4>

                      <div className="matched-skills">
                        {matchedSkills.map((skill) => (
                          <span
                            className="matched-skill"
                            key={skill}
                          >
                            {skill}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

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
                      <strong>All Skills:</strong>{" "}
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
