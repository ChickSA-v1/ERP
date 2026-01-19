"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { formatCurrency, formatNumber } from "@/lib/utils";
import { KPICard } from "@/components/dashboard/KPICard";
import { SpendChart } from "@/components/dashboard/SpendChart";
import { CategoryBreakdown } from "@/components/dashboard/CategoryBreakdown";
import { AlertsPanel } from "@/components/dashboard/AlertsPanel";
import { TopVendors } from "@/components/dashboard/TopVendors";
import {
  DollarSign,
  TrendingUp,
  FileCheck,
  AlertTriangle,
} from "lucide-react";

export default function DashboardPage() {
  const { data: summary, isLoading: summaryLoading } = useQuery({
    queryKey: ["dashboard", "summary"],
    queryFn: async () => {
      const response = await api.get("/v1/dashboard/summary");
      return response.data.data;
    },
  });

  const { data: spendData } = useQuery({
    queryKey: ["dashboard", "spend-over-time"],
    queryFn: async () => {
      const response = await api.get("/v1/dashboard/spend-over-time?period=month&months=6");
      return response.data.data;
    },
  });

  const { data: categoryData } = useQuery({
    queryKey: ["dashboard", "category-breakdown"],
    queryFn: async () => {
      const response = await api.get("/v1/dashboard/category-breakdown");
      return response.data.data;
    },
  });

  const { data: vendorData } = useQuery({
    queryKey: ["dashboard", "top-vendors"],
    queryFn: async () => {
      const response = await api.get("/v1/dashboard/top-vendors?limit=5");
      return response.data.data;
    },
  });

  const { data: alerts } = useQuery({
    queryKey: ["dashboard", "alerts"],
    queryFn: async () => {
      const response = await api.get("/v1/dashboard/alerts");
      return response.data.data;
    },
  });

  if (summaryLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500">Financial overview and insights</p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard
          title="MTD Spend"
          value={formatCurrency(summary?.mtd_spend || 0, "SAR")}
          icon={DollarSign}
          trend={summary?.change_percentage}
          trendLabel="vs last month"
          data-testid="kpi-mtd-spend"
        />
        <KPICard
          title="Last Month"
          value={formatCurrency(summary?.last_month_spend || 0, "SAR")}
          icon={TrendingUp}
          data-testid="kpi-last-month"
        />
        <KPICard
          title="Pending Review"
          value={formatNumber(summary?.pending_review || 0)}
          icon={FileCheck}
          variant={summary?.pending_review > 10 ? "warning" : "default"}
          data-testid="kpi-pending-review"
        />
        <KPICard
          title="Total Expenses"
          value={formatNumber(summary?.total_expenses || 0)}
          icon={AlertTriangle}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <SpendChart data={spendData || []} />
        </div>
        <div>
          <CategoryBreakdown data={categoryData || []} />
        </div>
      </div>

      {/* Bottom Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <TopVendors data={vendorData || []} />
        <AlertsPanel alerts={alerts || []} />
      </div>
    </div>
  );
}
