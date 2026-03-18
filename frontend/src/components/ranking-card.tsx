"use client";

import { type LucideIcon } from "lucide-react";

interface RankingCardProps {
  title: string;
  value: string;
  subtitle: string;
  color?: string;
  icon?: LucideIcon;
}

export function RankingCard({
  title,
  value,
  subtitle,
  color = "text-civic-blue",
  icon: Icon,
}: RankingCardProps) {
  return (
    <div className="card-hover rounded-xl bg-white ring-1 ring-border p-5 animate-fade-in">
      {/* Icon area */}
      {Icon && (
        <div
          className={`flex items-center justify-center w-10 h-10 rounded-full mb-3 ${
            color === "text-civic-red"
              ? "bg-civic-red-light text-civic-red"
              : color === "text-civic-amber"
                ? "bg-civic-yellow-light text-civic-amber"
                : color === "text-civic-green"
                  ? "bg-civic-green-light text-civic-green"
                  : "bg-civic-blue-muted text-civic-blue"
          }`}
        >
          <Icon className="w-5 h-5" />
        </div>
      )}

      {/* Value */}
      <p className={`text-2xl font-bold tabular-nums animate-count-up ${color}`}>
        {value}
      </p>

      {/* Title */}
      <p className="text-sm text-muted-foreground mt-1">{title}</p>

      {/* Subtitle */}
      <p className="text-xs text-muted-foreground/70 mt-0.5 truncate">{subtitle}</p>
    </div>
  );
}
