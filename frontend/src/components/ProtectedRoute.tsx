import { Navigate } from "react-router-dom";

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  return localStorage.getItem("access_token") ? children : <Navigate to="/login" replace />;
}
