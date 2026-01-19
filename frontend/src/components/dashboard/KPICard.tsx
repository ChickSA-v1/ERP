import { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { Card, CardContent } from "@/components/ui/card";
import { TrendingUp, TrendingDown } from "lucide-react";

interface KPICardProps {
  title: string;
  value: string | number;
  icon: LucideIcon;
  trend?: number;
  trendLabel?: string;
  variant?: "default" | "warning" | "success" | "danger";
  "data-testid"?: string;
}

export function KPICard({
  title,
  value,
  icon: Icon,
  trend,
  trendLabel,
  variant = "default",
  "data-testid": testId,
}: KPICardProps) {
  const variantStyles = {
    default: "bg-white",
    warning: "bg-yellow-50 border-yellow-200",
    success: "bg-green-50 border-green-200",
    danger: "bg-red-50 border-red-200",
  };

  const iconStyles = {
    default: "bg-primary/10 text-primary",
    warning: "bg-yellow-100 text-yellow-600",
    success: "bg-green-100 text-green-600",
    danger: "bg-red-100 text-red-600",
  };

  return (
    <Card className={cn(variantStyles[variant])} data-testid={testId}>
      <CardContent className="p-6">
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-sm font-medium text-gray-500">{title}</p>
            <p className="text-2xl font-bold">{value}</p>
            {trend !== undefined && (
              <div className="flex items-center text-sm">
                {trend >= 0 ? (
                  <TrendingUp className="h-4 w-4 text-green-500 mr-1" />
                ) : (
                  <TrendingDown className="h-4 w-4 text-red-500 mr-1" />
                )}
                <span
                  className={cn(
                    "font-medium",
                    trend >= 0 ? "text-green-600" : "text-red-600"
                  )}
                >
                  {Math.abs(trend).toFixed(1)}%
                </span>
                {trendLabel && (
                  <span className="text-gray-400 ml-1">{trendLabel}</span>
                )}
              </div>
            )}
          </div>
          <div className={cn("p-3 rounded-full", iconStyles[variant])}>
            <Icon className="h-6 w-6" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
