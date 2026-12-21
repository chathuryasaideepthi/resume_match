
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../services/api";

function Login() {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    email: "",
    password: "",
  });

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function handleChange(e) {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  }


async function handleSubmit(e) {
  e.preventDefault();
  setError("");
  setLoading(true);

  try {
    const response = await api.post("/auth/login", formData);

    const data = response.data;
    const user = data.user;

    localStorage.setItem("access_token", data.access_token);
    localStorage.setItem("user", JSON.stringify(user));

    const role = user.role?.trim().toLowerCase();

    if (role === "candidate") {
      navigate("/candidate/dashboard");
    } else if (role === "recruiter") {
      navigate("/recruiter/dashboard");
    } else {
      localStorage.removeItem("access_token");
      localStorage.removeItem("user");
      setError("Invalid user role.");
    }

  } catch (err) {
    setError(
      err.response?.data?.detail || "Invalid email or password."
    );
  } finally {
    setLoading(false);
  }
}

  return (
    <div className="auth-container">
      <form className="auth-card" onSubmit={handleSubmit}>
        <h2>Welcome Back!</h2>
        <p>Login to your ResumeMatch account.</p>

        {error && <div className="error-message">{error}</div>}

        <label>Email Address</label>
        <input
          type="email"
          name="email"
          placeholder="Enter your email"
          value={formData.email}
          onChange={handleChange}
          required
        />

        <label>Password</label>
        <input
          type="password"
          name="password"
          placeholder="Enter your password"
          value={formData.password}
          onChange={handleChange}
          required
        />

        <button type="submit" disabled={loading}>
          {loading ? "Logging in..." : "Login"}
        </button>

        <p className="auth-footer">
          Don't have an account? <Link to="/register">Register</Link>
        </p>
      </form>
    </div>
  );
}

export default Login;
