import { useEffect, useState } from "react";
import { employees as empApi, attendance as attApi, events as eventApi } from "../api/endpoints";
import { PageHeader } from "../components/Layout";
import { Card, Badge, Spinner, EmptyState } from "../components/ui/Misc";
import { Save, CalendarCheck } from "lucide-react";

const today = () => new Date().toISOString().slice(0, 10);
const STATUSES = ["present", "half_day", "absent"];

export default function Attendance() {
  const [date, setDate] = useState(today());
  const [emps, setEmps] = useState([]);
  const [events, setEvents] = useState([]);
  const [rows, setRows] = useState({}); // empId -> {status, overtime_hours, event}
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => { eventApi.list().then((r) => setEvents(r.data.results || r.data)); }, []);

  const load = async () => {
    setLoading(true); setSaved(false);
    const [eRes, aRes] = await Promise.all([
      empApi.list({ employment_status: "active" }),
      attApi.list({ date }),
    ]);
    const list = eRes.data.results || eRes.data;
    const existing = aRes.data.results || aRes.data;
    const map = {};
    list.forEach((e) => { map[e.id] = { status: "present", overtime_hours: 0, event: e.assigned_event || "" }; });
    existing.forEach((a) => {
      map[a.employee] = { status: a.status, overtime_hours: a.overtime_hours || 0, event: a.event || "" };
    });
    setEmps(list); setRows(map); setLoading(false);
  };

  useEffect(() => { load(); }, [date]);

  const set = (id, k, v) => setRows((r) => ({ ...r, [id]: { ...r[id], [k]: v } }));

  const save = async () => {
    setSaving(true);
    const records = emps.map((e) => ({
      employee: e.id,
      status: rows[e.id].status,
      overtime_hours: Number(rows[e.id].overtime_hours) || 0,
      event: rows[e.id].event || null,
      approved: true,
    }));
    await attApi.bulk({ date, records });
    setSaving(false); setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  return (
    <>
      <PageHeader title="Attendance" subtitle="Mark daily attendance for all active staff and workers."
        action={
          <button className="btn btn-primary" disabled={saving || loading} onClick={save}>
            <Save size={16} /> {saving ? "Saving…" : "Save attendance"}
          </button>
        } />

      <Card className="mb-4">
        <div className="flex items-center gap-3">
          <CalendarCheck size={18} className="text-slate-400" />
          <label className="label mb-0">Date</label>
          <input className="input max-w-[200px]" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          {saved && <span className="text-sm text-emerald-600 font-medium ml-2">✓ Saved</span>}
        </div>
      </Card>

      <Card>
        {loading ? <Spinner /> : emps.length === 0 ? <EmptyState>No active employees.</EmptyState> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-100">
                  <th className="py-2 font-medium">Employee</th>
                  <th className="py-2 font-medium">Type</th>
                  <th className="py-2 font-medium">Status</th>
                  <th className="py-2 font-medium">Overtime (hrs)</th>
                  <th className="py-2 font-medium">Event</th>
                </tr>
              </thead>
              <tbody>
                {emps.map((e) => (
                  <tr key={e.id} className="border-b border-slate-50">
                    <td className="py-2.5 font-medium text-slate-800">{e.full_name}</td>
                    <td className="py-2.5"><Badge value={e.employee_type} /></td>
                    <td className="py-2.5">
                      <div className="flex gap-1">
                        {STATUSES.map((s) => (
                          <button key={s} type="button"
                            onClick={() => set(e.id, "status", s)}
                            className={`rounded-md px-2.5 py-1 text-xs font-medium capitalize transition ${
                              rows[e.id]?.status === s
                                ? s === "present" ? "bg-emerald-600 text-white"
                                  : s === "half_day" ? "bg-amber-500 text-white" : "bg-red-600 text-white"
                                : "bg-slate-100 text-slate-500 hover:bg-slate-200"}`}>
                            {s.replace("_", " ")}
                          </button>
                        ))}
                      </div>
                    </td>
                    <td className="py-2.5">
                      <input className="input w-24" type="number" min="0" step="0.5"
                        value={rows[e.id]?.overtime_hours ?? 0}
                        disabled={e.employee_type === "casual"}
                        onChange={(ev) => set(e.id, "overtime_hours", ev.target.value)} />
                    </td>
                    <td className="py-2.5">
                      <select className="input min-w-[140px]" value={rows[e.id]?.event || ""}
                        onChange={(ev) => set(e.id, "event", ev.target.value)}>
                        <option value="">— None —</option>
                        {events.map((ev) => <option key={ev.id} value={ev.id}>{ev.name}</option>)}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
