"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { formatCurrency, formatDate, cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Download,
  Search,
  Filter,
  ChevronLeft,
  ChevronRight,
  CheckCircle,
  Clock,
  FileText,
} from "lucide-react";

interface Expense {
  id: string;
  amount: number;
  currency: string;
  expense_date: string;
  vat_amount: number | null;
  description: string | null;
  status: string;
  vendor_name: string | null;
  category_name: string | null;
  cost_center_name: string | null;
  has_receipt: boolean;
  created_at: string;
}

export default function ExpensesPage() {
  const [page, setPage] = useState(0);
  const [searchTerm, setSearchTerm] = useState("");
  const limit = 20;

  const { data, isLoading } = useQuery({
    queryKey: ["expenses", page],
    queryFn: async () => {
      const response = await api.get(
        `/v1/expenses?skip=${page * limit}&limit=${limit}`
      );
      return response.data;
    },
  });

  const expenses = data?.data as Expense[] | undefined;
  const total = data?.meta?.total || 0;
  const totalPages = Math.ceil(total / limit);

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "approved":
        return (
          <span className="inline-flex items-center px-2 py-1 text-xs font-medium rounded-full bg-green-50 text-green-700">
            <CheckCircle className="h-3 w-3 mr-1" />
            Approved
          </span>
        );
      case "pending":
        return (
          <span className="inline-flex items-center px-2 py-1 text-xs font-medium rounded-full bg-yellow-50 text-yellow-700">
            <Clock className="h-3 w-3 mr-1" />
            Pending
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2 py-1 text-xs font-medium rounded-full bg-gray-50 text-gray-700">
            {status}
          </span>
        );
    }
  };

  const handleExport = async () => {
    try {
      const response = await api.get("/v1/expenses/export/csv");
      const { content, filename } = response.data.data;

      // Create and download file
      const blob = new Blob([content], { type: "text/csv" });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error("Export failed:", error);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Expenses</h1>
          <p className="text-gray-500">View and manage all expenses</p>
        </div>
        <Button onClick={handleExport} data-testid="export-button">
          <Download className="h-4 w-4 mr-2" />
          Export CSV
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex items-center space-x-4">
            <div className="relative flex-1 max-w-sm">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Search expenses..."
                className="pl-10"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
            <Button variant="outline">
              <Filter className="h-4 w-4 mr-2" />
              Filters
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Expenses Table */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="flex items-center justify-center h-64">
              <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary"></div>
            </div>
          ) : expenses && expenses.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b bg-gray-50">
                    <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider p-4">
                      Date
                    </th>
                    <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider p-4">
                      Vendor
                    </th>
                    <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider p-4">
                      Category
                    </th>
                    <th className="text-right text-xs font-medium text-gray-500 uppercase tracking-wider p-4">
                      Amount
                    </th>
                    <th className="text-center text-xs font-medium text-gray-500 uppercase tracking-wider p-4">
                      Receipt
                    </th>
                    <th className="text-center text-xs font-medium text-gray-500 uppercase tracking-wider p-4">
                      Status
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {expenses.map((expense) => (
                    <tr
                      key={expense.id}
                      className="hover:bg-gray-50 cursor-pointer"
                    >
                      <td className="p-4 text-sm">
                        {formatDate(expense.expense_date)}
                      </td>
                      <td className="p-4">
                        <p className="text-sm font-medium">
                          {expense.vendor_name || "Unknown"}
                        </p>
                        {expense.description && (
                          <p className="text-xs text-gray-500 truncate max-w-[200px]">
                            {expense.description}
                          </p>
                        )}
                      </td>
                      <td className="p-4 text-sm text-gray-600">
                        {expense.category_name || "-"}
                      </td>
                      <td className="p-4 text-right">
                        <p className="text-sm font-medium">
                          {formatCurrency(expense.amount, expense.currency)}
                        </p>
                        {expense.vat_amount && (
                          <p className="text-xs text-gray-500">
                            VAT: {formatCurrency(expense.vat_amount, expense.currency)}
                          </p>
                        )}
                      </td>
                      <td className="p-4 text-center">
                        {expense.has_receipt ? (
                          <FileText className="h-4 w-4 text-green-500 mx-auto" />
                        ) : (
                          <span className="text-xs text-gray-400">-</span>
                        )}
                      </td>
                      <td className="p-4 text-center">
                        {getStatusBadge(expense.status)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {/* Pagination */}
              <div className="flex items-center justify-between p-4 border-t">
                <p className="text-sm text-gray-500">
                  Showing {page * limit + 1} to{" "}
                  {Math.min((page + 1) * limit, total)} of {total} expenses
                </p>
                <div className="flex items-center space-x-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setPage(page - 1)}
                    disabled={page === 0}
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </Button>
                  <span className="text-sm text-gray-600">
                    Page {page + 1} of {totalPages}
                  </span>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setPage(page + 1)}
                    disabled={page >= totalPages - 1}
                  >
                    <ChevronRight className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            </div>
          ) : (
            <div className="text-center py-12 text-gray-500">
              No expenses found
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
