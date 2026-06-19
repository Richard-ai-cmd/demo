import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { login } from "../api/auth";

export function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    if (!email.trim() || !password.trim()) {
      setError("Email and password are required.");
      return;
    }
    try {
      const token = await login(email, password);
      localStorage.setItem("access_token", token.access_token);
      navigate("/");
    } catch {
      setError("Login failed. Check your email and password.");
    }
  }

  return (
    <main className="page auth-page">
      <section className="auth-panel">
        <p className="eyebrow">Creator access</p>
        <h1>Login</h1>
        <form className="form" onSubmit={onSubmit}>
          <input aria-label="Email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email" />
          <input aria-label="Password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Password" />
          {error && <p role="alert" className="error-text">{error}</p>}
          <button className="primary-button" type="submit">Login</button>
        </form>
        <p className="muted">No account? <Link to="/register">Register</Link></p>
      </section>
    </main>
  );
}
