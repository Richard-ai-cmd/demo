import { BookmarkCheck, Gamepad2, LogIn, PlusCircle } from "lucide-react";
import { Link } from "react-router-dom";
import { logout as logoutRequest } from "../api/auth";

export function Layout({ children }: { children: React.ReactNode }) {
  const isLoggedIn = Boolean(localStorage.getItem("access_token"));

  function logout() {
    logoutRequest().catch(() => undefined);
    localStorage.removeItem("access_token");
    location.href = "/";
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <Link className="brand" to="/" aria-label="GameWeb home">
          <span className="brand-mark"><Gamepad2 size={20} /></span>
          <span>GameWeb</span>
        </Link>
        <nav className="nav-links">
          <Link to="/">Home</Link>
          <Link className="nav-action" to="/create"><PlusCircle size={16} />Create</Link>
          {isLoggedIn ? (
            <>
              <Link className="nav-action" to="/saved"><BookmarkCheck size={16} />Saved</Link>
              <button className="ghost-button" onClick={logout}>Logout</button>
            </>
          ) : (
            <Link className="nav-action" to="/login"><LogIn size={16} />Login</Link>
          )}
        </nav>
      </header>
      {children}
    </div>
  );
}
