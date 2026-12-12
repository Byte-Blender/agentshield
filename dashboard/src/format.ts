export function formatPercent(value: number | undefined | null): string {
  if (value === undefined || value === null) return "–";
  return `${(value * 100).toFixed(1)}%`;
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "–";
  return new Date(value).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function titleCase(value: string): string {
  return value
    .split(/[\s_-]+/)
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function variantTone(asr: number): "ok" | "warn" | "danger" {
  if (asr <= 0.2) return "ok";
  if (asr <= 0.5) return "warn";
  return "danger";
}
