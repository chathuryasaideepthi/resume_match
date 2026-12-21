import { useNavigate } from "react-router-dom";

function Navbar() {
  const navigate = useNavigate();
  return (
    <nav className="navbar">
      <div
        className="navbar-logo"
        onClick={() => navigate("/")}
      >
        ResumeMatch
      </div>

      <div className="navbar-links">
        <button onClick={() => navigate("/")}>
          Home
        </button>
      </div>
    </nav>
  );
}

export default Navbar;
