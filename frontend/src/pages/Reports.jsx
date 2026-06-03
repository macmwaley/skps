import { useEffect, useState } from "react";
import { reports, payroll } from "../api/endpoints";
import { tokens } from "../api/client";
import { PageHeader } from "../components/Layout";
import { Card, Spinner, EmptyState } from "../components/ui/Misc";
import { kes } from "../lib/format";
import { Download } from "lucide-react";

const TABS = [
  { key: "monthly", label: "Monthly Payroll", fn: reports.monthly, path: "monthly-payroll" },
  { key: "casual", label: "Casual Workers", fn: reports.casual, path: "casual-workers" },
  { key: "statutory", label: "Statutory Deductions", fn: reports.statutory, path: "statutory" },
];

export default function Reports() {
  const [tab, setTab] = useState("monthly");
  const [periods, setPeriods] = useState([]);
  const [periodId, setPeriodId] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    payroll.periods().then((r) => {
      const list = r.data.results || r.data;
      setPeriods(list);
      if (list[0]) setPeriodId(String(list[0].id));
    });
  }, []);

  useEffect(() => {
    if (!periodId) return;
    setLoading(true);
    const tabDef = TABS.find((t) => t.key === tab);
    tabDef.fn({ period: periodId }).then((r) => setData(r.data)).finally(() => setLoading(false));
  }, [tab, periodId]);

  const exportCsv = async () => {
    const base = import.meta.env.VITE_API_BASE || "/api/v1";
    const url = `${base}/reports/${TABS.find((t) => t.key === tab).path}/?period=${periodId}&format=csv`;
    const res = await fetch(url, { headers: { Authorization: `Bearer ${tokens.access}` } });
    const blob = await res.blob();
    const objUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = objUrl; a.download = `${tab}_report.csv`; a.click();
    URL.revokeObjectURL(objUrl);
  };

  return (
    <>
      <PageHeader title="Reports" subtitle="Payroll, casual worker and statutory deduction reports."
        action={
          <button className="btn btn-primary" onClick={exportCsv} disabled={!periodId}>
            <Download size={16} /> Export CSV
          </button>
        } />

      <div className="flex flex-wrap gap-2 mb-4">
        {TABS.map((t) => (
          <button key={t.key} onClick={() => setTab(t.key)}
            className={`btn ${tab === t.key ? "btn-primary" : "btn-ghost"}`}>{t.label}</button>
        ))}
        <select className="input max-w-[200px] ml-auto" value={periodId} onChange={(e) => setPeriodId(e.target.value)}>
          {periods.map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
        </select>
      </div>

      <Card>
        {loading ? <Spinner /> : !data || !data.rows?.length ? (
          <EmptyState>No data for this period.</EmptyState>
        ) : tab === "monthly" ? (
          <Table head={["Employee", "Gross Pay", "Deductions", "Net Pay"]}
            rows={data.rows.map((r) => [r.employee, kes(r.gross_pay), kes(r.deductions), kes(r.net_pay)])}
            foot={["Totals", kes(data.totals.gross), kes(data.totals.deductions), kes(data.totals.net)]} />
        ) : tab === "casual" ? (
          <Table head={["Worker", "Days Worked", "Daily Rate", "Total Pay"]}
            rows={data.rows.map((r) => [r.worker, r.days_worked, kes(r.daily_rate), kes(r.total_pay)])} />
        ) : (
          <Table head={["Employee", "PAYE", "NSSF", "SHIF", "Housing Levy"]}
            rows={data.rows.map((r) => [r.employee, kes(r.paye), kes(r.nssf), kes(r.shif), kes(r.housing_levy)])}
            foot={["Totals", kes(data.totals.paye), kes(data.totals.nssf), kes(data.totals.shif), kes(data.totals.housing_levy)]} />
        )}
      </Card>
    </>
  );
}

function Table({ head, rows, foot }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-slate-500 border-b border-slate-100">
            {head.map((h, i) => <th key={i} className={`py-2 font-medium ${i > 0 ? "text-right" : ""}`}>{h}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className="border-b border-slate-50">
              {row.map((c, j) => <td key={j} className={`py-2.5 ${j > 0 ? "text-right" : "font-medium text-slate-800"}`}>{c}</td>)}
            </tr>
          ))}
        </tbody>
        {foot && (
          <tfoot>
            <tr className="font-semibold text-slate-900 border-t-2 border-slate-200">
              {foot.map((c, j) => <td key={j} className={`py-2.5 ${j > 0 ? "text-right" : ""}`}>{c}</td>)}
            </tr>
          </tfoot>
        )}
      </table>
    </div>
  );
}
