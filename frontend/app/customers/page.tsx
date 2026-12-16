"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Search, UserRound } from "lucide-react";
import { api } from "@/lib/api";
import { useVaada } from "@/components/VaadaProvider";
import type { CustomerSummary } from "@/lib/types";

export default function CustomersPage() {
  const { shopId } = useVaada();
  const [customers, setCustomers] = useState<CustomerSummary[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .customers(shopId)
      .then(setCustomers)
      .finally(() => setLoading(false));
  }, [shopId]);

  const filtered = customers.filter(
    (c) =>
      c.name.toLowerCase().includes(query.toLowerCase()) ||
      c.notes_summary.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Customer Memory Cards</h2>
          <p className="text-sm text-[#6c6057] mt-1">
            Fictional boutique customers with stored measurements, preferences, and Hindsight memory citations.
          </p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-[#6c6057] absolute left-3 top-3" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search customer or preference..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-[#d7cbbd] bg-[#faf7f2] text-sm"
          />
        </div>
      </div>

      {loading ? (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 text-sm text-[#6c6057]">
          Loading customers...
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((cust) => (
            <Link
              key={cust.id}
              href={`/customers/${cust.id}`}
              className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3 hover:border-[#0f6e62] transition shadow-xs block"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className="h-9 w-9 rounded-full bg-[#eef6f5] text-[#0f6e62] flex items-center justify-center">
                    <UserRound className="w-4 h-4" />
                  </div>
                  <div>
                    <h3 className="font-bold text-sm">{cust.name}</h3>
                    <p className="text-[11px] text-[#6c6057]">{cust.phone_fake}</p>
                  </div>
                </div>
                {cust.return_count > 0 && (
                  <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-red-100 text-red-900">
                    {cust.return_count} return
                  </span>
                )}
              </div>

              <p className="text-xs text-[#4a4039] line-clamp-2 min-h-[32px]">
                {cust.notes_summary || "No custom preference notes yet."}
              </p>

              <div className="flex items-center gap-3 text-[11px] text-[#6c6057] pt-2 border-t border-[#efe6d8]">
                <span>{cust.order_count} orders</span>
                <span>{cust.late_count} late</span>
                <span className="ml-auto font-semibold text-[#0f6e62]">View memory →</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
