import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { PartyPopper } from "lucide-react";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setError("");
    setBusy(true);
    try {
      await login(username.trim(), password);
      navigate("/");
    } catch (e) {
      setError(e?.response?.data?.detail || "Invalid username or password.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen grid place-items-center bg-slate-100 px-4">
      <div className="w-full max-w-sm">
        <div className="flex items-center justify-center gap-2 mb-6">
          <PartyPopper className="text-brand-600" size={28} />
          <div>
            <p className="font-semibold text-slate-900 leading-tight">Super Kids Entertainers</p>
            <p className="text-xs text-slate-500">Payroll Management System</p>
          </div>
        </div>
        <div className="card p-6">
          <h1 className="text-lg font-semibold text-slate-900 mb-1">Sign in</h1>
          <p className="text-sm text-slate-500 mb-5">Administrator access only.</p>
          {error && (
            <div className="mb-4 rounded-lg bg-red-50 text-red-700 text-sm px-3 py-2">{error}</div>
          )}
          <label className="label">Username</label>
          <input className="input mb-3" value={username} autoFocus
            onChange={(e) => setUsername(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit()} />
          <label className="label">Password</label>
          <input className="input mb-5" type="password" value={password}
            onChange={(e) => setPassword(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit()} />
          <button className="btn btn-primary w-full" disabled={busy} onClick={submit}>
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </div>
        <p className="text-center text-xs text-slate-400 mt-4">
          Demo: <span className="font-medium text-slate-500">admin / Admin@12345</span>
        </p>
      </div>
    </div>
  );
}
