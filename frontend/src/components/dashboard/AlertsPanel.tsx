import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { AlertTriangle, Info, AlertCircle } from "lucide-react";
import { cn } from "@/lib/utils";

interface Alert {
  type: "warning" | "info" | "alert";
  title: string;
  message: string;
  action?: string;
  action_url?: string;
}

interface AlertsPanelProps {
  alerts: Alert[];
}

export function AlertsPanel({ alerts }: AlertsPanelProps) {
  const getAlertIcon = (type: string) => {
    switch (type) {
      case "warning":
        return AlertTriangle;
      case "alert":
        return AlertCircle;
      default:
        return Info;
    }
  };

  const getAlertStyles = (type: string) => {
    switch (type) {
      case "warning":
        return "bg-yellow-50 border-yellow-200 text-yellow-800";
      case "alert":
        return "bg-red-50 border-red-200 text-red-800";
      default:
        return "bg-blue-50 border-blue-200 text-blue-800";
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Alerts</CardTitle>
      </CardHeader>
      <CardContent>
        {alerts.length > 0 ? (
          <div className="space-y-3">
            {alerts.map((alert, index) => {
              const Icon = getAlertIcon(alert.type);
              return (
                <div
                  key={index}
                  className={cn(
                    "p-3 rounded-lg border",
                    getAlertStyles(alert.type)
                  )}
                >
                  <div className="flex items-start">
                    <Icon className="h-5 w-5 mr-2 mt-0.5 flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-sm">{alert.title}</p>
                      <p className="text-sm opacity-90 mt-0.5">
                        {alert.message}
                      </p>
                      {alert.action && alert.action_url && (
                        <Link href={alert.action_url}>
                          <Button
                            variant="link"
                            className="h-auto p-0 text-sm mt-1"
                          >
                            {alert.action} &rarr;
                          </Button>
                        </Link>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center h-32 text-gray-500">
            <Info className="h-8 w-8 mb-2 text-gray-300" />
            <p>No alerts at this time</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
