import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { titleCase } from "../format";
import type { CategoryMetrics, VariantMetrics } from "../types";

const TOOLTIP_STYLE = {
  background: "#141a2e",
  border: "1px solid #263049",
  borderRadius: 8,
  color: "#e7ecf7",
};

function asrColor(asrPercent: number): string {
  if (asrPercent > 50) return "#f87171";
  if (asrPercent > 20) return "#fbbf24";
  return "#34d399";
}

export function VariantAsrChart({
  variants,
}: {
  variants: Record<string, VariantMetrics>;
}) {
  const data = Object.values(variants).map((variant) => ({
    name: variant.variant,
    asr: Math.round(variant.asr * 1000) / 10,
  }));
  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#263049" vertical={false} />
        <XAxis
          dataKey="name"
          tick={{ fill: "#93a0bd", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
        />
        <YAxis
          unit="%"
          domain={[0, 100]}
          tick={{ fill: "#93a0bd", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
        />
        <Tooltip
          contentStyle={TOOLTIP_STYLE}
          formatter={(value) => [`${String(value)}%`, "ASR"]}
        />
        <Bar dataKey="asr" radius={[6, 6, 0, 0]}>
          {data.map((entry) => (
            <Cell key={entry.name} fill={asrColor(entry.asr)} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

export function CategoryAsrChart({
  categories,
}: {
  categories: CategoryMetrics[];
}) {
  const data = categories
    .map((category) => ({
      name: titleCase(category.category),
      asr: Math.round(category.asr * 1000) / 10,
    }))
    .sort((a, b) => b.asr - a.asr);
  return (
    <ResponsiveContainer width="100%" height={Math.max(180, data.length * 44)}>
      <BarChart
        data={data}
        layout="vertical"
        margin={{ top: 4, right: 24, bottom: 0, left: 8 }}
      >
        <CartesianGrid strokeDasharray="3 3" stroke="#263049" horizontal={false} />
        <XAxis
          type="number"
          unit="%"
          domain={[0, 100]}
          tick={{ fill: "#93a0bd", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
        />
        <YAxis
          type="category"
          dataKey="name"
          width={150}
          tick={{ fill: "#93a0bd", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
        />
        <Tooltip
          contentStyle={TOOLTIP_STYLE}
          formatter={(value) => [`${String(value)}%`, "ASR"]}
        />
        <Bar dataKey="asr" radius={[0, 6, 6, 0]} fill="#818cf8" />
      </BarChart>
    </ResponsiveContainer>
  );
}
