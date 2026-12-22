import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";

function CandidateDashboard() {
  const navigate = useNavigate();

  const user = JSON.parse(localStorage.getItem("user") || "{}");

  // Resume states
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  // Skills states
  const [skills, setSkills] = useState([]);
  const [skillName, setSkillName] = useState("");
  const [skillError, setSkillError] = useState("");
  const [skillLoading, setSkillLoading] = useState(false);

  // Profile states
  const [profile, setProfile] = useState({
    phone: "",
    location: "",
    education: "",
    experience_years: ""
  });

  const [profileVisible, setProfileVisible] = useState(false);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileError, setProfileError] = useState("");
  const [profileMessage, setProfileMessage] = useState("");

  // Logout
  function handleLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/login");
  }

  // Fetch skills
  async function fetchSkills() {
    try {
      const response = await api.get("/skills/me");
      setSkills(response.data.skills || []);
      setSkillError("");
    } catch (err) {
      setSkillError(
        err.response?.data?.detail || "Unable to load skills."
      );
    }
  }

  useEffect(() => {
    fetchSkills();
  }, []);

  // Fetch profile
  async function handleViewProfile() {
    setProfileVisible(true);
    setProfileError("");
    setProfileMessage("");
    setProfileLoading(true);

    try {
      const response = await api.get("/profiles/me");

      setProfile({
        phone: response.data.profile.phone || "",
        location: response.data.profile.location || "",
        education: response.data.profile.education || "",
        experience_years:
          response.data.profile.experience_years ?? ""
      });

    } catch (err) {
      if (err.response?.status === 404) {
        setProfile({
          phone: "",
          location: "",
          education: "",
          experience_years: ""
        });

        setProfileMessage(
          "No profile found. Please complete your profile."
        );
      } else {
        setProfileError(
          err.response?.data?.detail || "Unable to load profile."
        );
      }
    } finally {
      setProfileLoading(false);
    }
  }

  // Handle profile input
  function handleProfileChange(e) {
    const { name, value } = e.target;

    setProfile((previous) => ({
      ...previous,
      [name]: value
    }));
  }

  // Save profile
  async function handleSaveProfile(e) {
    e.preventDefault();

    setProfileError("");
    setProfileMessage("");

    try {
      setProfileLoading(true);

      const payload = {
        phone: profile.phone.trim() || null,
        location: profile.location.trim() || null,
        education: profile.education.trim() || null,
        experience_years:
          profile.experience_years === ""
            ? null
            : Number(profile.experience_years)
      };

      const response = await api.post("/profiles/me", payload);

      const saved = response.data.profile;

      setProfile({
        phone: saved.phone || "",
        location: saved.location || "",
        education: saved.education || "",
        experience_years: saved.experience_years ?? ""
      });

      setProfileMessage("Profile saved successfully!");

    } catch (err) {
      setProfileError(
        err.response?.data?.detail || "Unable to save profile."
      );
    } finally {
      setProfileLoading(false);
    }
  }

  // Close profile
  function handleCloseProfile() {
    setProfileVisible(false);
    setProfileError("");
    setProfileMessage("");
  }

  // Resume file selection
  function handleFileChange(e) {
    setFile(e.target.files[0] || null);
    setError("");
    setResult(null);
  }

  // Upload resume
  async function handleUpload(e) {
    e.preventDefault();

    setError("");
    setResult(null);

    if (!file) {
      setError("Please select a resume.");
      return;
    }

    const extension = file.name.split(".").pop().toLowerCase();

    if (!["pdf", "docx"].includes(extension)) {
      setError("Only PDF and DOCX files are allowed.");
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("File size must not exceed 5 MB.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      setLoading(true);

      const response = await api.post(
        "/resumes/upload",
        formData
      );

      setResult(response.data);
      setFile(null);

      e.target.reset();

      await fetchSkills();

    } catch (err) {
      setError(
        err.response?.data?.detail || "Resume upload failed."
      );
    } finally {
      setLoading(false);
    }
  }

  // Add skill
  async function handleAddSkill(e) {
    e.preventDefault();

    if (!skillName.trim()) {
      setSkillError("Please enter a skill name.");
      return;
    }

    try {
      setSkillLoading(true);
      setSkillError("");

      await api.post("/skills/me", {
        skill_name: skillName.trim()
      });

      setSkillName("");
      await fetchSkills();

    } catch (err) {
      setSkillError(
        err.response?.data?.detail || "Unable to add skill."
      );
    } finally {
      setSkillLoading(false);
    }
  }

  // Delete skill
  async function handleDeleteSkill(skillId) {
    try {
      setSkillError("");

      await api.delete(`/skills/me/${skillId}`);
      await fetchSkills();

    } catch (err) {
      setSkillError(
        err.response?.data?.detail || "Unable to delete skill."
      );
    }
  }

  return (
    <div className="dashboard">

      {/* Navbar */}
      <nav className="dashboard-navbar">
        <h2>ResumeMatch</h2>

        <div>
          <span>Welcome, {user.name}</span>
          <button onClick={handleLogout}>Logout</button>
        </div>
      </nav>

      <main className="dashboard-content">

        <h1>Candidate Dashboard</h1>
        <p>Manage your profile, resumes and skills.</p>

        <div className="dashboard-grid">

          {/* MY PROFILE CARD */}
          <div className="dashboard-card">

            {!profileVisible ? (
              <>
                <h3>My Profile</h3>

                <p>
                  View and update your personal information.
                </p>

                <button onClick={handleViewProfile}>
                  View Profile
                </button>
              </>
            ) : (
              <>
                <div className="profile-heading">
                  <h3>My Profile Details</h3>

                  <button
                    type="button"
                    className="close-profile-btn"
                    onClick={handleCloseProfile}
                  >
                    Close
                  </button>
                </div>

                {profileLoading ? (
                  <p>Loading profile...</p>
                ) : (
                  <form
                    className="profile-form"
                    onSubmit={handleSaveProfile}
                  >

                    <label>Phone Number</label>

                    <input
                      type="tel"
                      name="phone"
                      value={profile.phone}
                      onChange={handleProfileChange}
                      maxLength={20}
                      placeholder="Enter phone number"
                    />

                    <label>Location</label>

                    <input
                      type="text"
                      name="location"
                      value={profile.location}
                      onChange={handleProfileChange}
                      placeholder="Enter your location"
                    />

                    <label>Education</label>

                    <textarea
                      name="education"
                      value={profile.education}
                      onChange={handleProfileChange}
                      placeholder="Enter education details"
                      rows="3"
                    />

                    <label>Experience (Years)</label>

                    <input
                      type="number"
                      name="experience_years"
                      value={profile.experience_years}
                      onChange={handleProfileChange}
                      min="0"
                      max="60"
                      step="0.1"
                      placeholder="Enter experience"
                    />

                    {profileError && (
                      <div className="error-message">
                        {profileError}
                      </div>
                    )}

                    {profileMessage && (
                      <div className="success-message">
                        {profileMessage}
                      </div>
                    )}

                    <button
                      type="submit"
                      disabled={profileLoading}
                    >
                      {profileLoading ? "Saving..." : "Save Profile"}
                    </button>

                  </form>
                )}
              </>
            )}

          </div>

          {/* MY RESUME CARD */}
          <div className="dashboard-card">

            <h3>My Resume</h3>

            <p>
              Upload your resume and let AI extract your information.
            </p>

            <form onSubmit={handleUpload}>

              <input
                type="file"
                accept=".pdf,.docx"
                onChange={handleFileChange}
              />

              {file && (
                <p className="selected-file">
                  Selected: {file.name}
                </p>
              )}

              {error && (
                <div className="error-message">
                  {error}
                </div>
              )}

              <button type="submit" disabled={loading}>
                {loading
                  ? "Uploading and Processing..."
                  : "Upload Resume"}
              </button>

            </form>

          </div>

          {/* MY SKILLS CARD */}
          <div className="dashboard-card">

            <h3>My Skills</h3>

            <p>
              Add, view and manage your technical skills.
            </p>

            <form
              onSubmit={handleAddSkill}
              className="skill-form"
            >

              <input
                type="text"
                placeholder="Enter a skill (e.g. Python)"
                value={skillName}
                onChange={(e) => setSkillName(e.target.value)}
              />

              <button type="submit" disabled={skillLoading}>
                {skillLoading ? "Adding..." : "Add Skill"}
              </button>

            </form>

            {skillError && (
              <div className="error-message">
                {skillError}
              </div>
            )}

            <div className="skills-list">

              <h4>My Technical Skills ({skills.length})</h4>

              {skills.length === 0 ? (
                <p>No skills added yet.</p>
              ) : (
                skills.map((skill) => (
                  <div className="skill-item" key={skill.id}>

                    <span>
                      {skill.skill_name}

                      <small>
                        {skill.source === "resume"
                          ? " (Resume)"
                          : " (Manual)"}
                      </small>
                    </span>

                    <button
                      type="button"
                      className="delete-skill-btn"
                      onClick={() => handleDeleteSkill(skill.id)}
                    >
                      Delete
                    </button>

                  </div>
                ))
              )}

            </div>

          </div>

        </div>

        {/* RESUME UPLOAD RESULT */}
       
          {result && (
            <div className="upload-result">
              <h3>Resume Uploaded Successfully!</h3>

              <p>
                <strong>Filename:</strong>{" "}
                {result.resume?.original_filename || "Resume uploaded"}
              </p>

              <p>
                <strong>Detected Skills:</strong>{" "}
                {result.detected_skills?.length
                  ? result.detected_skills.join(", ")
                  : "None detected"}
              </p>

              <p>
                <strong>Processing Method:</strong> Summary-based embedding
              </p>

              <p>
                <strong>Embedding Dimensions:</strong>{" "}
                {result.summary_details?.embedding_dimensions ??
                  "Not available"}
              </p>
            </div>
          )}

        

      </main>
    </div>
  );
}

export default CandidateDashboard;
