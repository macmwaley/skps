import { useEffect, useState } from "react";
import { employees as empApi, allowances as allowApi, events as eventApi } from "../api/endpoints";
import { PageHeader } from "../components/Layout";
import { Card, Badge, Modal, Spinner, EmptyState } from "../components/ui/Misc";
import { kes } from "../lib/format";
import { Plus, Pencil, Trash2, Search } from "lucide-react";

const BLANK = {
  employee_type: "permanent", first_name: "", last_name: "", national_id: "",
  phone_number: "", email: "", kra_pin: "", nssf_number: "", shif_number: "",
  position: "", monthly_salary: "", daily_rate: "", bank_name: "", bank_account: "",
  employment_date: "", employment_status: "active", assigned_event: "",
};

export default function Employees() {
  const [list, setList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [events, setEvents] = useState([]);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [modal, setModal] = useState(false);
  const [form, setForm] = useState(BLANK);
  const [editing, setEditing] = useState(null);
  const [allowRows, setAllowRows] = useState([]);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  const load = () => {
    setLoading(true);
    const params = {};
    if (typeFilter) params.employee_type = typeFilter;
    if (search) params.search = search;
    empApi.list(params).then((r) => setList(r.data.results || r.data)).finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, [typeFilter]);
  useEffect(() => { eventApi.list().then((r) => setEvents(r.data.results || r.data)); }, []);

  const openCreate = () => {
    setEditing(null); setForm(BLANK); setAllowRows([]); setErrors({}); setModal(true);
  };
  const openEdit = (e) => {
    setEditing(e);
    setForm({ ...BLANK, ...e,
      monthly_salary: e.monthly_salary || "", daily_rate: e.daily_rate || "",
      assigned_event: e.assigned_event || "" });
    setAllowRows((e.allowances || []).map((a) => ({ ...a })));
    setErrors({}); setModal(true);
  };

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const isPerm = form.employee_type === "permanent";

  const save = async () => {
    setSaving(true); setErrors({});
    const payload = { ...form };
    // strip type-irrelevant fields & empties
    if (isPerm) { delete payload.daily_rate; delete payload.assigned_event; }
    else {
      delete payload.monthly_salary; delete payload.kra_pin; delete payload.nssf_number;
      delete payload.shif_number; delete payload.position; delete payload.bank_name;
      delete payload.bank_account; delete payload.employment_date;
    }
    Object.keys(payload).forEach((k) => { if (payload[k] === "") delete payload[k]; });

    try {
      let emp;
      if (editing) emp = (await empApi.update(editing.id, payload)).data;
      else emp = (await empApi.create(payload)).data;

      // sync allowances (permanent only): delete removed, create new ones
      if (isPerm) {
        const original = editing ? (editing.allowances || []) : [];
        const keptIds = allowRows.filter((r) => r.id).map((r) => r.id);
        for (const o of original) if (!keptIds.includes(o.id)) await allowApi.remove(o.id);
        for (const r of allowRows) {
          if (!r.id && r.name && r.amount) {
            await allowApi.create({ employee: emp.id, name: r.name, amount: r.amount, taxable: r.taxable ?? true });
          }
        }
      }
      setModal(false); load();
    } catch (e) {
      setErrors(e?.response?.data || { detail: "Could not save employee." });
    } finally { setSaving(false); }
  };

  const remove = async (e) => {
    if (!confirm(`Delete ${e.full_name}? This cannot be undone.`)) return;
    await empApi.remove(e.id); load();
  };

  return (
    <>
      <PageHeader title="Employees" subtitle="Manage permanent staff and casual workers."
        action={<button className="btn btn-primary" onClick={openCreate}><Plus size={16} /> Add Employee</button>} />

      <Card className="mb-4">
        <div className="flex flex-wrap gap-3 items-center">
          <div className="relative flex-1 min-w-[200px]">
            <Search size={16} className="absolute left-3 top-2.5 text-slate-400" />
            <input className="input pl-9" placeholder="Search name, ID, number…"
              value={search} onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()} />
          </div>
          <select className="input max-w-[180px]" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
            <option value="">All types</option>
            <option value="permanent">Permanent</option>
            <option value="casual">Casual</option>
          </select>
        </div>
      </Card>

      <Card>
        {loading ? <Spinner /> : list.length === 0 ? <EmptyState>No employees found.</EmptyState> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-100">
                  <th className="py-2 font-medium">No.</th>
                  <th className="py-2 font-medium">Name</th>
                  <th className="py-2 font-medium">Type</th>
                  <th className="py-2 font-medium">Position</th>
                  <th className="py-2 font-medium text-right">Salary / Rate</th>
                  <th className="py-2 font-medium">Status</th>
                  <th className="py-2 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {list.map((e) => (
                  <tr key={e.id} className="border-b border-slate-50">
                    <td className="py-2.5 font-mono text-xs text-slate-500">{e.employee_number}</td>
                    <td className="py-2.5 font-medium text-slate-800">{e.full_name}</td>
                    <td className="py-2.5"><Badge value={e.employee_type} /></td>
                    <td className="py-2.5 text-slate-600">{e.position || (e.assigned_event_name ? `Event: ${e.assigned_event_name}` : "—")}</td>
                    <td className="py-2.5 text-right">{e.employee_type === "permanent" ? kes(e.monthly_salary) : `${kes(e.daily_rate)}/day`}</td>
                    <td className="py-2.5"><Badge value={e.employment_status} /></td>
                    <td className="py-2.5">
                      <div className="flex justify-end gap-1">
                        <button className="btn btn-ghost p-2" onClick={() => openEdit(e)}><Pencil size={15} /></button>
                        <button className="btn btn-ghost p-2 text-red-600" onClick={() => remove(e)}><Trash2 size={15} /></button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={modal} onClose={() => setModal(false)} wide
        title={editing ? `Edit ${editing.full_name}` : "Add Employee"}>
        {errors.detail && <div className="mb-3 rounded-lg bg-red-50 text-red-700 text-sm px-3 py-2">{errors.detail}</div>}

        <div className="grid grid-cols-2 gap-4">
          <div className="col-span-2">
            <label className="label">Employee Type</label>
            <div className="flex gap-2">
              {["permanent", "casual"].map((t) => (
                <button key={t} type="button"
                  className={`btn ${form.employee_type === t ? "btn-primary" : "btn-ghost border border-slate-200"} flex-1 capitalize`}
                  onClick={() => set("employee_type", t)} disabled={!!editing}>{t}</button>
              ))}
            </div>
          </div>

          <Field label="First Name" err={errors.first_name}>
            <input className="input" value={form.first_name} onChange={(e) => set("first_name", e.target.value)} />
          </Field>
          <Field label="Last Name" err={errors.last_name}>
            <input className="input" value={form.last_name} onChange={(e) => set("last_name", e.target.value)} />
          </Field>
          <Field label="National ID" err={errors.national_id}>
            <input className="input" value={form.national_id} onChange={(e) => set("national_id", e.target.value)} />
          </Field>
          <Field label="Phone Number" err={errors.phone_number}>
            <input className="input" value={form.phone_number} onChange={(e) => set("phone_number", e.target.value)} />
          </Field>

          {isPerm ? (
            <>
              <Field label="KRA PIN" err={errors.kra_pin}>
                <input className="input" value={form.kra_pin} onChange={(e) => set("kra_pin", e.target.value)} />
              </Field>
              <Field label="Email" err={errors.email}>
                <input className="input" value={form.email} onChange={(e) => set("email", e.target.value)} />
              </Field>
              <Field label="NSSF Number" err={errors.nssf_number}>
                <input className="input" value={form.nssf_number} onChange={(e) => set("nssf_number", e.target.value)} />
              </Field>
              <Field label="SHIF Number" err={errors.shif_number}>
                <input className="input" value={form.shif_number} onChange={(e) => set("shif_number", e.target.value)} />
              </Field>
              <Field label="Position" err={errors.position}>
                <input className="input" value={form.position} onChange={(e) => set("position", e.target.value)} />
              </Field>
              <Field label="Monthly Salary (KES)" err={errors.monthly_salary}>
                <input className="input" type="number" value={form.monthly_salary} onChange={(e) => set("monthly_salary", e.target.value)} />
              </Field>
              <Field label="Bank Name" err={errors.bank_name}>
                <input className="input" value={form.bank_name} onChange={(e) => set("bank_name", e.target.value)} />
              </Field>
              <Field label="Bank Account" err={errors.bank_account}>
                <input className="input" value={form.bank_account} onChange={(e) => set("bank_account", e.target.value)} />
              </Field>
              <Field label="Employment Date" err={errors.employment_date}>
                <input className="input" type="date" value={form.employment_date || ""} onChange={(e) => set("employment_date", e.target.value)} />
              </Field>
              <Field label="Status" err={errors.employment_status}>
                <select className="input" value={form.employment_status} onChange={(e) => set("employment_status", e.target.value)}>
                  <option value="active">Active</option>
                  <option value="inactive">Inactive</option>
                  <option value="terminated">Terminated</option>
                </select>
              </Field>
            </>
          ) : (
            <>
              <Field label="Daily Rate (KES)" err={errors.daily_rate}>
                <input className="input" type="number" value={form.daily_rate} onChange={(e) => set("daily_rate", e.target.value)} />
              </Field>
              <Field label="Assigned Event" err={errors.assigned_event}>
                <select className="input" value={form.assigned_event} onChange={(e) => set("assigned_event", e.target.value)}>
                  <option value="">— None —</option>
                  {events.map((ev) => <option key={ev.id} value={ev.id}>{ev.name}</option>)}
                </select>
              </Field>
              <Field label="Status" err={errors.employment_status}>
                <select className="input" value={form.employment_status} onChange={(e) => set("employment_status", e.target.value)}>
                  <option value="active">Active</option>
                  <option value="inactive">Inactive</option>
                </select>
              </Field>
            </>
          )}
        </div>

        {isPerm && (
          <div className="mt-5 border-t border-slate-100 pt-4">
            <div className="flex items-center justify-between mb-2">
              <label className="label mb-0">Allowances</label>
              <button type="button" className="text-sm text-brand-600 hover:underline"
                onClick={() => setAllowRows((r) => [...r, { name: "", amount: "", taxable: true }])}>
                + Add allowance
              </button>
            </div>
            {allowRows.length === 0 && <p className="text-xs text-slate-400">No allowances.</p>}
            {allowRows.map((row, i) => (
              <div key={i} className="flex gap-2 items-center mb-2">
                <input className="input flex-1" placeholder="Name (e.g. House)" value={row.name}
                  onChange={(e) => setAllowRows((r) => r.map((x, j) => j === i ? { ...x, name: e.target.value } : x))} />
                <input className="input w-32" type="number" placeholder="Amount" value={row.amount}
                  onChange={(e) => setAllowRows((r) => r.map((x, j) => j === i ? { ...x, amount: e.target.value } : x))} />
                <label className="flex items-center gap-1 text-xs text-slate-600 whitespace-nowrap">
                  <input type="checkbox" checked={row.taxable ?? true}
                    onChange={(e) => setAllowRows((r) => r.map((x, j) => j === i ? { ...x, taxable: e.target.checked } : x))} />
                  Taxable
                </label>
                <button type="button" className="btn btn-ghost p-2 text-red-600"
                  onClick={() => setAllowRows((r) => r.filter((_, j) => j !== i))}><Trash2 size={15} /></button>
              </div>
            ))}
          </div>
        )}

        <div className="flex justify-end gap-2 mt-6">
          <button className="btn btn-ghost" onClick={() => setModal(false)}>Cancel</button>
          <button className="btn btn-primary" disabled={saving} onClick={save}>{saving ? "Saving…" : "Save"}</button>
        </div>
      </Modal>
    </>
  );
}

function Field({ label, err, children }) {
  return (
    <div>
      <label className="label">{label}</label>
      {children}
      {err && <p className="text-xs text-red-600 mt-1">{Array.isArray(err) ? err[0] : err}</p>}
    </div>
  );
}
