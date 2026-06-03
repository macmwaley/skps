import { useEffect, useState } from "react";
import { config } from "../api/endpoints";
import { useAuth } from "../context/AuthContext";
import { auth } from "../api/endpoints";
import { PageHeader } from "../components/Layout";
import { Card, Spinner } from "../components/ui/Misc";
import { Save, ShieldCheck } from "lucide-react";

const RATE_FIELDS = [
  { key: "personal_relief", label: "Personal Relief (KES/month)" },
  { key: "nssf_rate", label: "NSSF Rate (e.g. 0.06)" },
  { key: "nssf_lower_limit", label: "NSSF Lower Limit (Tier I)" },
  { key: "nssf_upper_limit", label: "NSSF Upper Limit (Tier II)" },
  { key: "shif_rate", label: "SHIF Rate (e.g. 0.0275)" },
  { key: "shif_minimum", label: "SHIF Minimum (KES)" },
  { key: "housing_levy_rate", label: "Housing Levy Rate (e.g. 0.015)" },
  { key: "overtime_multiplier", label: "Overtime Multiplier" },
  { key: "monthly_hours", label: "Standard Monthly Hours" },
];

export default function Settings() {
  const [cfg, setCfg] = useState(null);
  const [bands, setBands] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  const load = () => {
    setLoading(true);
    config.active().then((r) => { setCfg(r.data); setBands(r.data.paye_bands || []); }).finally(() => setLoading(false));
  };
  useEffect(() => { load(); }, []);

  const setField = (k, v) => setCfg((c) => ({ ...c, [k]: v }));
  const setBand = (i, k, v) => setBands((b) => b.map((x, j) => j === i ? { ...x, [k]: v } : x));

  const save = async () => {
    setSaving(true); setMsg("");
    try {
      await config.update(cfg.id, {
        personal_relief: cfg.personal_relief, nssf_rate: cfg.nssf_rate,
        nssf_lower_limit: cfg.nssf_lower_limit, nssf_upper_limit: cfg.nssf_upper_limit,
        shif_rate: cfg.shif_rate, shif_minimum: cfg.shif_minimum,
        housing_levy_rate: cfg.housing_levy_rate, overtime_multiplier: cfg.overtime_multiplier,
        monthly_hours: cfg.monthly_hours, apply_statutory_to_casuals: cfg.apply_statutory_to_casuals,
      });
      for (const b of bands) {
        await config.updateBand(b.id, { lower_bound: b.lower_bound, upper_bound: b.upper_bound, rate: b.rate });
      }
      setMsg("Saved. New runs will use these rates; existing payslips are unchanged.");
      load();
    } catch (e) {
      setMsg("Could not save changes.");
    } finally { setSaving(false); }
  };

  if (loading) return <Spinner />;
  if (!cfg) return <Card><p className="text-sm text-slate-500">No active statutory configuration found. Seed the database first.</p></Card>;

  return (
    <>
      <PageHeader title="Settings" subtitle="Configurable Kenyan statutory deduction rates."
        action={<button className="btn btn-primary" disabled={saving} onClick={save}><Save size={16} /> {saving ? "Saving…" : "Save changes"}</button>} />

      {msg && <div className="mb-4 rounded-lg bg-brand-50 text-brand-800 text-sm px-4 py-2">{msg}</div>}

      <Card className="mb-6">
        <div className="flex items-center gap-2 mb-1">
          <ShieldCheck size={18} className="text-brand-600" />
          <h2 className="font-semibold text-slate-900">{cfg.name}</h2>
        </div>
        <p className="text-xs text-slate-500 mb-5">Effective {cfg.effective_date}. Rates entered as decimals (6% = 0.06).</p>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {RATE_FIELDS.map((f) => (
            <div key={f.key}>
              <label className="label">{f.label}</label>
              <input className="input" type="number" step="any" value={cfg[f.key] ?? ""}
                onChange={(e) => setField(f.key, e.target.value)} />
            </div>
          ))}
          <div className="flex items-center gap-2 mt-6">
            <input id="casuals" type="checkbox" checked={!!cfg.apply_statutory_to_casuals}
              onChange={(e) => setField("apply_statutory_to_casuals", e.target.checked)} />
            <label htmlFor="casuals" className="text-sm text-slate-700">Apply statutory deductions to casuals</label>
          </div>
        </div>
      </Card>

      <Card className="mb-6">
        <h2 className="font-semibold text-slate-900 mb-4">PAYE Bands (monthly, progressive)</h2>
        <div className="space-y-2">
          <div className="grid grid-cols-3 gap-3 text-xs font-medium text-slate-500 px-1">
            <span>Lower Bound (KES)</span><span>Upper Bound (blank = ∞)</span><span>Rate (e.g. 0.30)</span>
          </div>
          {bands.map((b, i) => (
            <div key={b.id} className="grid grid-cols-3 gap-3">
              <input className="input" type="number" value={b.lower_bound}
                onChange={(e) => setBand(i, "lower_bound", e.target.value)} />
              <input className="input" type="number" value={b.upper_bound ?? ""}
                placeholder="∞" onChange={(e) => setBand(i, "upper_bound", e.target.value || null)} />
              <input className="input" type="number" step="any" value={b.rate}
                onChange={(e) => setBand(i, "rate", e.target.value)} />
            </div>
          ))}
        </div>
      </Card>

      <ChangePassword />
    </>
  );
}

function ChangePassword() {
  const [oldp, setOld] = useState("");
  const [newp, setNew] = useState("");
  const [msg, setMsg] = useState("");
  const submit = async () => {
    setMsg("");
    try {
      await auth.changePassword(oldp, newp);
      setMsg("Password changed."); setOld(""); setNew("");
    } catch (e) {
      setMsg(e?.response?.data?.old_password?.[0] || e?.response?.data?.new_password?.[0] || "Could not change password.");
    }
  };
  return (
    <Card>
      <h2 className="font-semibold text-slate-900 mb-4">Change Password</h2>
      {msg && <div className="mb-3 rounded-lg bg-slate-100 text-slate-700 text-sm px-3 py-2">{msg}</div>}
      <div className="grid sm:grid-cols-2 gap-4 max-w-xl">
        <div>
          <label className="label">Current Password</label>
          <input className="input" type="password" value={oldp} onChange={(e) => setOld(e.target.value)} />
        </div>
        <div>
          <label className="label">New Password</label>
          <input className="input" type="password" value={newp} onChange={(e) => setNew(e.target.value)} />
        </div>
      </div>
      <button className="btn btn-ghost mt-4" onClick={submit}>Update password</button>
    </Card>
  );
}
