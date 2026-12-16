"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Brain, Ruler } from "lucide-react";
import { api } from "@/lib/api";
import type { CustomerDetail } from "@/lib/types";

export default function CustomerDetailPage() {
  const params = useParams<{ id: string }>();
  const [detail, setDetail] = useState<CustomerDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!params?.id) return;
    setLoading(true);
    api
      .customerDetail(params.id)
      .then(setDetail)
      .finally(() => setLoading(false));
  }, [params?.id]);

  if (loading) {
    return (
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 text-sm text-[#6c6057]">
        Recalling customer memories from Hindsight...
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 text-sm">
        Customer not found.
      </div>
    );
  }

  const { customer, orders, recalled_memories, memory_online } = detail;

  return (
    <div className="space-y-6">
      <Link href="/customers" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0f6e62] hover:underline">
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Customers
      </Link>

      {/* Customer Header */}
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-6 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold">{customer.name}</h2>
            <p className="text-sm text-[#6c6057]">{customer.phone_fake} (fictional demo ID)</p>
          </div>
          <div className="flex gap-2 text-xs">
            <span className="px-3 py-1.5 rounded-xl bg-[#faf7f2] border border-[#e8dfd3] font-semibold">
              {customer.order_count} orders
            </span>
            <span className="px-3 py-1.5 rounded-xl bg-amber-50 border border-amber-200 font-semibold text-amber-900">
              {customer.late_count} late
            </span>
            <span className="px-3 py-1.5 rounded-xl bg-red-50 border border-red-200 font-semibold text-red-900">
              {customer.return_count} returns
            </span>
          </div>
        </div>

        <p className="text-sm text-[#2e2722]">{customer.notes_summary}</p>

        {/* Measurements / Preferences */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1 text-xs font-bold text-[#0f6e62]">
            <Ruler className="w-3.5 h-3.5" /> Saved Preferences:
          </span>
          {Object.entries(customer.preferences_json || {}).map(([k, v]) => (
            <span key={k} className="px-2.5 py-1 rounded-lg bg-[#eef6f5] border border-[#cce4e0] text-xs font-medium">
              {k}: <strong>{String(v)}</strong>
            </span>
          ))}
        </div>
      </div>

      {/* Vaada Remembers Panel */}
      <div className="bg-[#fdf8f3] rounded-2xl border border-[#f0dcc8] p-6 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Brain className="w-5 h-5 text-[#b85d19]" />
            <h3 className="text-lg font-bold">Vaada Remembers</h3>
          </div>
          <span className="text-xs font-medium text-[#8a4714]">
            {memory_online ? "Recalled via Hindsight" : "Local fallback mirror"}
          </span>
        </div>

        {recalled_memories.length === 0 ? (
          <p className="text-xs text-[#6c6057]">No memories recalled for this customer yet.</p>
        ) : (
          <div className="space-y-2.5">
            {recalled_memories.map((m) => (
              <div key={m.memory_id} className="bg-white rounded-xl border border-[#f0dcc8] p-3.5 space-y-1">
                <p className="text-sm font-medium">{m.text}</p>
                <p className="text-[11px] text-[#8a4714]">
                  Why recalled: {m.why_recalled} · Category: {m.category}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Order History */}
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-6 space-y-3">
        <h3 className="text-lg font-bold">Order History</h3>
        <div className="divide-y divide-[#efe6d8]">
          {orders.map((o) => (
            <div key={o.id} className="py-3 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div>
                <span className="font-bold capitalize">
                  {o.embellishment !== "none" ? `${o.embellishment} ` : ""}
                  {o.fabric} {o.item_type}
                </span>
                {o.modifications && <span className="text-[#6c6057]"> · {o.modifications}</span>}
              </div>
              <div className="flex items-center gap-3">
                <span className="text-[#6c6057]">Promised: {o.promised_date}</span>
                {o.delivered_date && <span className="text-[#6c6057]">Actual: {o.delivered_date}</span>}
                <span className="px-2 py-0.5 rounded-full font-bold uppercase bg-[#faf7f2] border border-[#e8dfd3]">
                  {o.status}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
