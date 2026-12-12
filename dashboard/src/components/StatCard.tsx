interface StatCardProps {
  label: string;
  value: string;
  hint?: string;
  tone?: "ok" | "warn" | "danger" | "accent";
}

export function StatCard({ label, value, hint, tone }: StatCardProps) {
  return (
    <div className={`stat-card${tone ? ` tone-${tone}` : ""}`}>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  );
}
