import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { reports } from "../api/endpoints";
import { PageHeader } from "../components/Layout";
import { Card, StatCard, Badge, Spinner, EmptyState } from "../components/ui/Misc";
import { kes } from "../lib/format";
import { Users, PartyPopper, CalendarClock, CircleDollarSign } from "lucide-react";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    reports.dashboard().then((r) => setData(r.data)).finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner />;

  return (
    <>
      <PageHeader title="Dashboard" subtitle="Overview of employees and payroll activity." />
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard icon={Users} label="Permanent Employees" value={data.total_employees} accent="brand" />
        <StatCard icon={PartyPopper} label="Casual Workers" value={data.total_casual_workers} accent="amber" />
        <StatCard icon={CalendarClock} label="Upcoming Period" value={data.upcoming_period || "—"} accent="slate" />
        <StatCard icon={CircleDollarSign} label="Current Status"
          value={data.current_period ? data.current_period.status : "—"} accent="green" />
      </div>

      <Card>
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-slate-900">Recent Payroll Activity</h2>
          <Link to="/payroll" className="text-sm text-brand-600 hover:underline">View all</Link>
        </div>
        {data.recent_activity.length === 0 ? (
          <EmptyState>No payroll periods yet.</EmptyState>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-100">
                  <th className="py-2 font-medium">Period</th>
                  <th className="py-2 font-medium">Status</th>
                  <th className="py-2 font-medium text-right">Payslips</th>
                  <th className="py-2 font-medium text-right">Total Net</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_activity.map((p) => (
                  <tr key={p.id} className="border-b border-slate-50">
                    <td className="py-2.5">
                      <Link to={`/payroll/${p.id}`} className="text-brand-600 hover:underline">{p.label}</Link>
                    </td>
                    <td className="py-2.5"><Badge value={p.status} /></td>
                    <td className="py-2.5 text-right">{p.payslips}</td>
                    <td className="py-2.5 text-right font-medium">{kes(p.total_net)}</td>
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
