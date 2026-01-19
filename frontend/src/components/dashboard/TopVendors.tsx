import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatCurrency } from "@/lib/utils";

interface VendorData {
  vendor: string;
  total_spend: number;
  transaction_count: number;
}

interface TopVendorsProps {
  data: VendorData[];
}

export function TopVendors({ data }: TopVendorsProps) {
  const maxSpend = Math.max(...data.map((v) => v.total_spend), 1);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Top Vendors</CardTitle>
      </CardHeader>
      <CardContent>
        {data.length > 0 ? (
          <div className="space-y-4">
            {data.map((vendor, index) => (
              <div key={vendor.vendor} className="space-y-2">
                <div className="flex items-center justify-between">
                  <div className="flex items-center">
                    <span className="w-6 text-sm text-gray-400 font-medium">
                      {index + 1}.
                    </span>
                    <span className="text-sm font-medium truncate max-w-[180px]">
                      {vendor.vendor}
                    </span>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-medium">
                      {formatCurrency(vendor.total_spend, "SAR")}
                    </p>
                    <p className="text-xs text-gray-400">
                      {vendor.transaction_count} transactions
                    </p>
                  </div>
                </div>
                <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-primary rounded-full transition-all"
                    style={{
                      width: `${(vendor.total_spend / maxSpend) * 100}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="flex items-center justify-center h-32 text-gray-500">
            No vendor data available
          </div>
        )}
      </CardContent>
    </Card>
  );
}
