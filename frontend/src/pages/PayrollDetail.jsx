import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { payroll } from "../api/endpoints";
import { tokens } from "../api/client";
import { PageHeader } from "../components/Layout";
import { Card, Badge, Modal, Spinner, EmptyState } from "../components/ui/Misc";
import { kes } from "../lib/format";
import { Download, ArrowLeft, Eye } from "lucide-react";

export default function PayrollDetail() {
  const { id } = useParams();
  const [period, setPeriod] = useState(null);
  const [slips, setSlips] = useState([]);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState(null);

  useEffect(() => {
    Promise.all([
      payroll.periods({ id }),
      payroll.payslips({ period: id }),
    ]).then(([pRes, sRes]) => {
      const periods = pRes.data.results || pRes.data;
      setPeriod(Array.isArray(periods) ? periods.find((p) => String(p.id) === String(id)) : periods);
      setSlips(sRes.data.results || sRes.data);
    }).finally(() => setLoading(false));
  }, [id]);

  // PDF endpoint is token-protected; fetch as blob with auth header, then open.
  const downloadPdf = async (slip) => {
    const url = payroll.payslipPdf(slip.id);
    const res = await fetch(url, { headers: { Authorization: `Bearer ${tokens.access}` } });
    const blob = await res.blob();
    const objUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = objUrl;
    a.download = `payslip_${slip.employee_number}_${period?.label?.replace(/\s/g, "_")}.pdf`;
    a.click();
    URL.revokeObjectURL(objUrl);
  };

  if (loading) return <Spinner />;

  const totals = slips.reduce((acc, s) => ({
    gross: acc.gross + Number(s.gross_pay),
    ded: acc.ded + Number(s.total_deductions),
    net: acc.net + Number(s.net_pay),
  }), { gross: 0, ded: 0, net: 0 });

  return (
    <>
      <Link to="/payroll" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700 mb-3">
        <ArrowLeft size={15} /> Back to periods
      </Link>
      <PageHeader title={period ? period.label : "Payroll Period"}
        subtitle="Payslips generated for this period."
        action={period && <Badge value={period.status} />} />

      <div className="grid sm:grid-cols-3 gap-4 mb-6">
        <Card><p className="text-sm text-slate-500">Total Gross</p><p className="text-xl font-semibold text-slate-900">{kes(totals.gross)}</p></Card>
        <Card><p className="text-sm text-slate-500">Total Deductions</p><p className="text-xl font-semibold text-slate-900">{kes(totals.ded)}</p></Card>
        <Card><p className="text-sm text-slate-500">Total Net Pay</p><p className="text-xl font-semibold text-emerald-700">{kes(totals.net)}</p></Card>
      </div>

      <Card>
        {slips.length === 0 ? (
          <EmptyState>No payslips yet. Run this payroll period from the Payroll page.</EmptyState>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-100">
                  <th className="py-2 font-medium">Employee</th>
                  <th className="py-2 font-medium">Type</th>
                  <th className="py-2 font-medium text-right">Gross</th>
                  <th className="py-2 font-medium text-right">PAYE</th>
                  <th className="py-2 font-medium text-right">Deductions</th>
                  <th className="py-2 font-medium text-right">Net Pay</th>
                  <th className="py-2 font-medium text-right">Payslip</th>
                </tr>
              </thead>
              <tbody>
                {slips.map((s) => (
                  <tr key={s.id} className="border-b border-slate-50">
                    <td className="py-2.5">
                      <p className="font-medium text-slate-800">{s.employee_name}</p>
                      <p className="text-xs text-slate-400 font-mono">{s.employee_number}</p>
                    </td>
                    <td className="py-2.5"><Badge value={s.employee_type} /></td>
                    <td className="py-2.5 text-right">{kes(s.gross_pay)}</td>
                    <td className="py-2.5 text-right">{kes(s.paye)}</td>
                    <td className="py-2.5 text-right">{kes(s.total_deductions)}</td>
                    <td className="py-2.5 text-right font-medium text-emerald-700">{kes(s.net_pay)}</td>
                    <td className="py-2.5">
                      <div className="flex justify-end gap-1">
                        <button className="btn btn-ghost p-2" onClick={() => setView(s)}><Eye size={15} /></button>
                        <button className="btn btn-ghost p-2 text-brand-600" onClick={() => downloadPdf(s)}><Download size={15} /></button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={!!view} onClose={() => setView(null)} title={view ? `Payslip — ${view.employee_name}` : ""}>
        {view && (
          <div className="text-sm">
            <div className="grid grid-cols-2 gap-y-1 mb-4 text-slate-600">
              <span>Employee No.</span><span className="text-right font-mono">{view.employee_number}</span>
              <span>Period</span><span className="text-right">{view.period_label}</span>
              {Number(view.days_worked) > 0 && (<><span>Days Worked</span><span className="text-right">{view.days_worked}</span></>)}
            </div>
            <p className="font-medium text-slate-700 mb-1">Earnings</p>
            <Row label="Basic Salary" value={view.basic_salary} />
            <Row label="Allowances" value={view.allowances} />
            <Row label="Overtime" value={view.overtime} />
            <Row label="Gross Pay" value={view.gross_pay} bold />
            <p className="font-medium text-slate-700 mt-4 mb-1">Deductions</p>
            <Row label="PAYE" value={view.paye} />
            <Row label="NSSF" value={view.nssf} />
            <Row label="SHIF" value={view.shif} />
            <Row label="Housing Levy" value={view.housing_levy} />
            <Row label="Other" value={view.other_deductions} />
            <Row label="Total Deductions" value={view.total_deductions} bold />
            <div className="mt-4 rounded-lg bg-brand-50 px-4 py-3 flex justify-between items-center">
              <span className="font-semibold text-brand-900">Net Pay</span>
              <span className="font-bold text-brand-900 text-lg">{kes(view.net_pay)}</span>
            </div>
            <button className="btn btn-primary w-full mt-4" onClick={() => downloadPdf(view)}>
              <Download size={16} /> Download PDF
            </button>
          </div>
        )}
      </Modal>
    </>
  );
}

function Row({ label, value, bold }) {
  return (
    <div className={`flex justify-between py-1 ${bold ? "border-t border-slate-100 mt-1 pt-1.5 font-semibold text-slate-900" : "text-slate-600"}`}>
      <span>{label}</span><span>{kes(value)}</span>
    </div>
  );
}
