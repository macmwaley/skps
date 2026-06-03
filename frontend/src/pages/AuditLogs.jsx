import { useEffect, useState } from "react";
import { reports } from "../api/endpoints";
import { PageHeader } from "../components/Layout";
import { Card, Badge, Spinner, EmptyState } from "../components/ui/Misc";
import { titleCase } from "../lib/format";

export default function AuditLogs() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    reports.auditLogs().then((r) => setLogs(r.data.results || r.data)).finally(() => setLoading(false));
  }, []);

  const fmt = (ts) => new Date(ts).toLocaleString("en-KE", { dateStyle: "medium", timeStyle: "short" });

  return (
    <>
      <PageHeader title="Audit Logs" subtitle="Append-only trail of sensitive administrator actions." />
      <Card>
        {loading ? <Spinner /> : logs.length === 0 ? <EmptyState>No audit entries yet.</EmptyState> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-100">
                  <th className="py-2 font-medium">When</th>
                  <th className="py-2 font-medium">Actor</th>
                  <th className="py-2 font-medium">Action</th>
                  <th className="py-2 font-medium">Target</th>
                  <th className="py-2 font-medium">IP</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.id} className="border-b border-slate-50">
                    <td className="py-2.5 text-slate-500 whitespace-nowrap">{fmt(l.created_at)}</td>
                    <td className="py-2.5 text-slate-700">{l.actor_name || "—"}</td>
                    <td className="py-2.5"><Badge value={l.action} /></td>
                    <td className="py-2.5 text-slate-600">{l.target || "—"}</td>
                    <td className="py-2.5 text-slate-400 font-mono text-xs">{l.ip_address || "—"}</td>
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
