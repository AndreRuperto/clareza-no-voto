import { type LucideIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: { label: string; href: string };
  className?: string;
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center rounded-xl border border-dashed border-grafite bg-folha px-6 py-12 text-center",
        className
      )}
    >
      <Icon aria-hidden className="mb-3 size-8 text-grafite" strokeWidth={1.75} />
      <h3 className="mb-1 font-sans text-base font-semibold text-tinta [font-stretch:100%]">{title}</h3>
      <p className="max-w-sm text-sm text-tinta-2">{description}</p>
      {action && (
        <Button variant="default" className="mt-6" render={<a href={action.href} />}>
          {action.label}
        </Button>
      )}
    </div>
  );
}
