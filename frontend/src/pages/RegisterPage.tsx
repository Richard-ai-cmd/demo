import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { register } from "../api/auth";

export function RegisterPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    if (!email.trim() || !displayName.trim() || !password.trim()) {
      setError("Email, display name, and password are required.");
      return;
    }
    try {
      await register(email, password, displayName);
      navigate("/login");
    } catch {
      setError("Registration failed. Use a different email.");
    }
  }

  return (
    <main className="page auth-page">
      <section className="auth-panel">
        <p className="eyebrow">Join the lab</p>
        <h1>Register</h1>
        <form className="form" onSubmit={onSubmit}>
          <input aria-label="Email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email" />
          <input aria-label="Display name" value={displayName} onChange={(event) => setDisplayName(event.target.value)} placeholder="Display name" />
          <input aria-label="Password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Password" />
          {error && <p role="alert" className="error-text">{error}</p>}
          <button className="primary-button" type="submit">Register</button>
        </form>
        <p className="muted">Already registered? <Link to="/login">Login</Link></p>
      </section>
    </main>
  );
}
