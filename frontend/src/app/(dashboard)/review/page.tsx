"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { formatCurrency, formatDate, cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  FileText,
  ChevronRight,
} from "lucide-react";

interface Extraction {
  id: string;
  document_id: string;
  document_filename: string;
  vendor_name: string | null;
  amount: number | null;
  currency: string;
  expense_date: string | null;
  vat_amount: number | null;
  category_guess: string | null;
  overall_confidence: number;
  confidence_scores: Record<string, number>;
  is_potential_duplicate: boolean;
  low_confidence_fields: string[];
  created_at: string;
}

export default function ReviewPage() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [editData, setEditData] = useState<Partial<Extraction>>({});

  const { data: queue, isLoading } = useQuery({
    queryKey: ["review-queue"],
    queryFn: async () => {
      const response = await api.get("/v1/review/queue?limit=50");
      return response.data.data as Extraction[];
    },
  });

  const approveMutation = useMutation({
    mutationFn: async (id: string) => {
      // If we have edits, update first
      if (Object.keys(editData).length > 0) {
        await api.put(`/v1/review/${id}`, editData);
      }
      return api.post(`/v1/review/${id}/approve`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["review-queue"] });
      setSelectedId(null);
      setEditData({});
    },
  });

  const rejectMutation = useMutation({
    mutationFn: async (id: string) => {
      return api.post(`/v1/review/${id}/reject`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["review-queue"] });
      setSelectedId(null);
      setEditData({});
    },
  });

  const selectedExtraction = queue?.find((e) => e.id === selectedId);

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return "text-green-600 bg-green-50";
    if (confidence >= 0.6) return "text-yellow-600 bg-yellow-50";
    return "text-red-600 bg-red-50";
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Review Queue</h1>
        <p className="text-gray-500">Review and approve extracted expenses</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Queue List */}
        <Card>
          <CardHeader>
            <CardTitle>Pending Review ({queue?.length || 0})</CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="flex items-center justify-center h-32">
                <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary"></div>
              </div>
            ) : queue && queue.length > 0 ? (
              <div className="space-y-2" data-testid="review-queue">
                {queue.map((extraction) => (
                  <button
                    key={extraction.id}
                    onClick={() => {
                      setSelectedId(extraction.id);
                      setEditData({});
                    }}
                    className={cn(
                      "w-full flex items-center justify-between p-3 rounded-lg border text-left transition-colors",
                      selectedId === extraction.id
                        ? "border-primary bg-primary/5"
                        : "hover:bg-gray-50"
                    )}
                    data-testid="review-item"
                  >
                    <div className="flex items-center space-x-3">
                      <FileText className="h-5 w-5 text-gray-400" />
                      <div>
                        <p className="font-medium text-sm">
                          {extraction.vendor_name || "Unknown Vendor"}
                        </p>
                        <p className="text-xs text-gray-400">
                          {extraction.amount
                            ? formatCurrency(extraction.amount, extraction.currency)
                            : "Amount unknown"}{" "}
                          &bull;{" "}
                          {extraction.expense_date || "Date unknown"}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      {extraction.is_potential_duplicate && (
                        <AlertTriangle className="h-4 w-4 text-yellow-500" />
                      )}
                      <span
                        className={cn(
                          "text-xs px-2 py-1 rounded-full",
                          getConfidenceColor(extraction.overall_confidence)
                        )}
                      >
                        {(extraction.overall_confidence * 100).toFixed(0)}%
                      </span>
                      <ChevronRight className="h-4 w-4 text-gray-400" />
                    </div>
                  </button>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                No items pending review
              </div>
            )}
          </CardContent>
        </Card>

        {/* Detail Panel */}
        <Card>
          <CardHeader>
            <CardTitle>Extraction Details</CardTitle>
          </CardHeader>
          <CardContent>
            {selectedExtraction ? (
              <div className="space-y-4">
                {/* Warnings */}
                {selectedExtraction.is_potential_duplicate && (
                  <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg flex items-start">
                    <AlertTriangle className="h-5 w-5 text-yellow-500 mr-2 mt-0.5" />
                    <div>
                      <p className="font-medium text-yellow-800">
                        Potential Duplicate
                      </p>
                      <p className="text-sm text-yellow-700">
                        This expense may already exist in the system.
                      </p>
                    </div>
                  </div>
                )}

                {selectedExtraction.low_confidence_fields.length > 0 && (
                  <div className="text-sm text-gray-500">
                    Low confidence:{" "}
                    {selectedExtraction.low_confidence_fields.join(", ")}
                  </div>
                )}

                {/* Editable Fields */}
                <div className="space-y-3">
                  <div>
                    <Label htmlFor="vendor" data-testid="vendor-input">
                      Vendor
                    </Label>
                    <Input
                      id="vendor"
                      value={editData.vendor_name ?? selectedExtraction.vendor_name ?? ""}
                      onChange={(e) =>
                        setEditData({ ...editData, vendor_name: e.target.value })
                      }
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <Label htmlFor="amount" data-testid="amount-input">
                        Amount
                      </Label>
                      <Input
                        id="amount"
                        type="number"
                        step="0.01"
                        value={editData.amount ?? selectedExtraction.amount ?? ""}
                        onChange={(e) =>
                          setEditData({
                            ...editData,
                            amount: parseFloat(e.target.value),
                          })
                        }
                      />
                    </div>
                    <div>
                      <Label htmlFor="currency">Currency</Label>
                      <Input
                        id="currency"
                        value={editData.currency ?? selectedExtraction.currency}
                        onChange={(e) =>
                          setEditData({ ...editData, currency: e.target.value })
                        }
                      />
                    </div>
                  </div>

                  <div>
                    <Label htmlFor="date">Date</Label>
                    <Input
                      id="date"
                      type="date"
                      value={editData.expense_date ?? selectedExtraction.expense_date ?? ""}
                      onChange={(e) =>
                        setEditData({ ...editData, expense_date: e.target.value })
                      }
                    />
                  </div>

                  <div>
                    <Label htmlFor="vat">VAT Amount</Label>
                    <Input
                      id="vat"
                      type="number"
                      step="0.01"
                      value={editData.vat_amount ?? selectedExtraction.vat_amount ?? ""}
                      onChange={(e) =>
                        setEditData({
                          ...editData,
                          vat_amount: parseFloat(e.target.value),
                        })
                      }
                    />
                  </div>

                  <div>
                    <Label htmlFor="category">Category (suggested)</Label>
                    <Input
                      id="category"
                      value={selectedExtraction.category_guess ?? ""}
                      disabled
                      className="bg-gray-50"
                    />
                  </div>
                </div>

                {/* Actions */}
                <div className="flex space-x-3 pt-4">
                  <Button
                    onClick={() => approveMutation.mutate(selectedExtraction.id)}
                    disabled={approveMutation.isPending}
                    className="flex-1"
                    data-testid="approve-button"
                  >
                    <CheckCircle className="h-4 w-4 mr-2" />
                    {approveMutation.isPending ? "Approving..." : "Approve"}
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => rejectMutation.mutate(selectedExtraction.id)}
                    disabled={rejectMutation.isPending}
                    className="flex-1"
                  >
                    <XCircle className="h-4 w-4 mr-2" />
                    Reject
                  </Button>
                </div>

                {/* Document info */}
                <div className="pt-4 border-t text-sm text-gray-500">
                  <p>Document: {selectedExtraction.document_filename}</p>
                  <p>Uploaded: {formatDate(selectedExtraction.created_at)}</p>
                </div>
              </div>
            ) : (
              <div className="text-center py-12 text-gray-500">
                Select an item from the queue to review
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
