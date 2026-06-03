import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { payroll } from "../api/endpoints";
import { PageHeader } from "../components/Layout";
import { Card, Badge, Modal, Spinner, EmptyState } from "../components/ui/Misc";
import { kes } from "../lib/format";
import { Plus, Play, Lock, ChevronRight } from "lucide-react";

const MONTHS = ["January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December"];

export default function Payroll() {
  const [periods, setPeriods] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modal, setModal] = useState(false);
  const now = new Date();
  const [form, setForm] = useState({ year: now.getFullYear(), month: now.getMonth() + 1, notes: "" });
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const load = () => {
    setLoading(true);
    payroll.periods().then((r) => setPeriods(r.data.results || r.data)).finally(() => setLoading(false));
  };
  useEffect(() => { load(); }, []);

  const create = async () => {
    setError("");
    try {
      await payroll.createPeriod(form);
      setModal(false); load();
    } catch (e) {
      setError(e?.response?.data?.non_field_errors?.[0] || "Could not create period (it may already exist).");
    }
  };

  const run = async (p) => {
    setBusy(p.id);
    try { await payroll.run(p.id); load(); } finally { setBusy(null); }
  };
  const finalize = async (p) => {
    if (!confirm(`Finalize ${p.label}? Payslips will be locked.`)) return;
    setBusy(p.id);
    try { await payroll.finalize(p.id); load(); } finally { setBusy(null); }
  };

  return (
    <>
      <PageHeader title="Payroll" subtitle="Process monthly payroll and manage periods."
        action={<button className="btn btn-primary" onClick={() => setModal(true)}><Plus size={16} /> New Period</button>} />

      <Card>
        {loading ? <Spinner /> : periods.length === 0 ? <EmptyState>No payroll periods yet. Create one to begin.</EmptyState> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-100">
                  <th className="py-2 font-medium">Period</th>
                  <th className="py-2 font-medium">Status</th>
                  <th className="py-2 font-medium text-right">Payslips</th>
                  <th className="py-2 font-medium text-right">Total Net</th>
                  <th className="py-2 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {periods.map((p) => (
                  <tr key={p.id} className="border-b border-slate-50">
                    <td className="py-3 font-medium text-slate-800">{p.label}</td>
                    <td className="py-3"><Badge value={p.status} /></td>
                    <td className="py-3 text-right">{p.payslip_count}</td>
                    <td className="py-3 text-right font-medium">{kes(p.total_net)}</td>
                    <td className="py-3">
                      <div className="flex justify-end gap-2">
                        {p.status !== "finalized" && (
                          <button className="btn btn-ghost border border-slate-200" disabled={busy === p.id} onClick={() => run(p)}>
                            <Play size={14} /> {busy === p.id ? "…" : p.status === "draft" ? "Run" : "Re-run"}
                          </button>
                        )}
                        {p.status === "processed" && (
                          <button className="btn btn-ghost border border-slate-200" disabled={busy === p.id} onClick={() => finalize(p)}>
                            <Lock size={14} /> Finalize
                          </button>
                        )}
                        <button className="btn btn-primary" onClick={() => navigate(`/payroll/${p.id}`)}>
                          View <ChevronRight size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={modal} onClose={() => setModal(false)} title="New Payroll Period">
        {error && <div className="mb-3 rounded-lg bg-red-50 text-red-700 text-sm px-3 py-2">{error}</div>}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="label">Month</label>
            <select className="input" value={form.month} onChange={(e) => setForm((f) => ({ ...f, month: Number(e.target.value) }))}>
              {MONTHS.map((m, i) => <option key={i} value={i + 1}>{m}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Year</label>
            <input className="input" type="number" value={form.year}
              onChange={(e) => setForm((f) => ({ ...f, year: Number(e.target.value) }))} />
          </div>
          <div className="col-span-2">
            <label className="label">Notes (optional)</label>
            <input className="input" value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} />
          </div>
        </div>
        <div className="flex justify-end gap-2 mt-6">
          <button className="btn btn-ghost" onClick={() => setModal(false)}>Cancel</button>
          <button className="btn btn-primary" onClick={create}>Create</button>
        </div>
      </Modal>
    </>
  );
}
