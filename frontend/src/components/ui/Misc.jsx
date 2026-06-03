export function Card({ className = "", children }) {
  return <div className={`card p-5 ${className}`}>{children}</div>;
}

export function StatCard({ icon: Icon, label, value, accent = "brand" }) {
  const map = { brand: "bg-brand-50 text-brand-700", green: "bg-emerald-50 text-emerald-700",
                amber: "bg-amber-50 text-amber-700", slate: "bg-slate-100 text-slate-700" };
  return (
    <div className="card p-5 flex items-center gap-4">
      <div className={`h-12 w-12 rounded-xl grid place-items-center ${map[accent]}`}>
        {Icon && <Icon size={22} />}
      </div>
      <div>
        <p className="text-2xl font-semibold text-slate-900 leading-tight">{value}</p>
        <p className="text-sm text-slate-500">{label}</p>
      </div>
    </div>
  );
}

const badgeColors = {
  active: "bg-emerald-100 text-emerald-700", present: "bg-emerald-100 text-emerald-700",
  finalized: "bg-emerald-100 text-emerald-700", processed: "bg-brand-100 text-brand-700",
  draft: "bg-slate-100 text-slate-600", inactive: "bg-slate-100 text-slate-600",
  terminated: "bg-red-100 text-red-700", absent: "bg-red-100 text-red-700",
  half_day: "bg-amber-100 text-amber-700", permanent: "bg-brand-100 text-brand-700",
  casual: "bg-purple-100 text-purple-700",
};
export function Badge({ value }) {
  const cls = badgeColors[value] || "bg-slate-100 text-slate-600";
  return <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${cls}`}>{String(value).replace(/_/g, " ")}</span>;
}

export function Modal({ open, onClose, title, children, wide }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-slate-900/40 p-4" onClick={onClose}>
      <div className={`card w-full ${wide ? "max-w-3xl" : "max-w-lg"} max-h-[90vh] overflow-y-auto p-6`} onClick={(e) => e.stopPropagation()}>
        <h3 className="text-lg font-semibold text-slate-900 mb-4">{title}</h3>
        {children}
      </div>
    </div>
  );
}

export function Spinner() {
  return <div className="flex justify-center py-10"><div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-600 border-t-transparent" /></div>;
}

export function EmptyState({ children }) {
  return <div className="text-center text-slate-400 py-12 text-sm">{children}</div>;
}
