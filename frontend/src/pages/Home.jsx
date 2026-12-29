
import "../index.css";
import { Link } from "react-router-dom";

function Home() {
  return (
    <div className="app">
      <nav className="navbar">
        <h2>ResumeMatch</h2>

        <div className="nav-links">
          <a href="#home">Home</a>
          <Link to="/login" className="login-btn">
            Login
          </Link>
          <Link to="/register" className="signup-btn">
            Register
          </Link>
        </div>
      </nav>

      <main className="hero" id="home">
        <div className="hero-content">
          <span className="tagline">
            INTELLIGENT RESUME MATCHING
          </span>

          <h1>
            Find the right talent.
            <br />
            <span>Smarter and faster.</span>
          </h1>

          <p>
            ResumeMatch helps recruiters discover relevant
            candidates through intelligent resume matching
            based on skills, experience, and job requirements.
          </p>

          <div className="hero-buttons">
            <Link to="/register" className="signup-btn">
              Get Started
            </Link>

            <Link to="/register" className="outline-btn">
              Explore Platform
            </Link>
          </div>

          <div className="features">
            <div>
              <h3>Semantic Search</h3>
              <p>
                Find relevant resumes using natural language.
              </p>
            </div>

            <div>
              <h3>Smart Matching</h3>
              <p>
                Match candidates using skills and experience.
              </p>
            </div>

            <div>
              <h3>Quick Access</h3>
              <p>
                Preview and download original candidate resumes.
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default Home;
