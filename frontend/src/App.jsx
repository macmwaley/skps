import { Routes, Route, Navigate } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Employees from "./pages/Employees";
import Attendance from "./pages/Attendance";
import Payroll from "./pages/Payroll";
import PayrollDetail from "./pages/PayrollDetail";
import Reports from "./pages/Reports";
import Settings from "./pages/Settings";
import AuditLogs from "./pages/AuditLogs";

const page = (el) => (
  <ProtectedRoute>
    <Layout>{el}</Layout>
  </ProtectedRoute>
);

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={page(<Dashboard />)} />
      <Route path="/employees" element={page(<Employees />)} />
      <Route path="/attendance" element={page(<Attendance />)} />
      <Route path="/payroll" element={page(<Payroll />)} />
      <Route path="/payroll/:id" element={page(<PayrollDetail />)} />
      <Route path="/reports" element={page(<Reports />)} />
      <Route path="/settings" element={page(<Settings />)} />
      <Route path="/audit" element={page(<AuditLogs />)} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
