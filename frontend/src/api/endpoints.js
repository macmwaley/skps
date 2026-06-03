import api from "./client";

export const auth = {
  login: (username, password) => api.post("/auth/login/", { username, password }),
  me: () => api.get("/auth/me/"),
  changePassword: (old_password, new_password) =>
    api.post("/auth/change-password/", { old_password, new_password }),
};

export const employees = {
  list: (params) => api.get("/employees/", { params }),
  create: (data) => api.post("/employees/", data),
  update: (id, data) => api.patch(`/employees/${id}/`, data),
  remove: (id) => api.delete(`/employees/${id}/`),
};

export const allowances = {
  create: (data) => api.post("/allowances/", data),
  remove: (id) => api.delete(`/allowances/${id}/`),
};

export const events = { list: () => api.get("/events/") };

export const attendance = {
  list: (params) => api.get("/attendance/", { params }),
  bulk: (data) => api.post("/attendance/bulk/", data),
  remove: (id) => api.delete(`/attendance/${id}/`),
};

export const payroll = {
  periods: (params) => api.get("/payroll-periods/", { params }),
  createPeriod: (data) => api.post("/payroll-periods/", data),
  run: (id) => api.post(`/payroll-periods/${id}/run/`),
  finalize: (id) => api.post(`/payroll-periods/${id}/finalize/`),
  payslips: (params) => api.get("/payslips/", { params }),
  payslipPdf: (id) => `${(import.meta.env.VITE_API_BASE || "/api/v1")}/payslips/${id}/pdf/`,
};

export const config = {
  active: () => api.get("/statutory-config/active/"),
  list: () => api.get("/statutory-config/"),
  update: (id, data) => api.patch(`/statutory-config/${id}/`, data),
  updateBand: (id, data) => api.patch(`/paye-bands/${id}/`, data),
};

export const reports = {
  dashboard: () => api.get("/dashboard/"),
  monthly: (params) => api.get("/reports/monthly-payroll/", { params }),
  casual: (params) => api.get("/reports/casual-workers/", { params }),
  statutory: (params) => api.get("/reports/statutory/", { params }),
  auditLogs: (params) => api.get("/audit-logs/", { params }),
};
