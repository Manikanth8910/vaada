"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle2, ExternalLink, RefreshCw, ShieldAlert, Volume2 } from "lucide-react";
import { api } from "@/lib/api";
import { speakText } from "@/lib/speech";
import { useVaada } from "@/components/VaadaProvider";
import type { DashboardOrdersResponse, OrderItem, StaffMember } from "@/lib/types";

const QUICK_CAUSES = [
  { icon: "🧵", text: "Embroidery vendor Kaveri Works delay" },
  { icon: "📏", text: "Sleeves too tight — fit issue" },
  { icon: "🎉", text: "Festival/wedding week backlog" },
  { icon: "✨", text: "Silk lining & hand-finishing delay" },
  { icon: "✅", text: "Delivered smoothly on schedule" },
];

const STATUS_BADGE_ICONS: Record<string, string> = {
  ready: "✅ Ready",
  delivered: "🚚 Delivered",
  late: "⏰ Late",
  returned: "↩️ Returned",
};

export default function DashboardPage() {
  const { shopId, lang, t } = useVaada();
  const [data, setData] = useState<DashboardOrdersResponse | null>(null);
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("open");
  const [loading, setLoading] = useState(true);
  const [selectedOrder, setSelectedOrder] = useState<OrderItem | null>(null);

  // Outcome modal fields
  const [outcomeStatus, setOutcomeStatus] = useState<"ready" | "delivered" | "late" | "returned">("delivered");
  const [actualDate, setActualDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [cause, setCause] = useState("");
  const [tailorName, setTailorName] = useState("");
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const [ordRes, staffRes] = await Promise.all([api.orders(shopId), api.staff(shopId)]);
      setData(ordRes);
      setStaff(staffRes);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [shopId]);

  const filteredOrders = (data?.orders || []).filter((o) => {
    if (statusFilter === "all") return true;
    if (statusFilter === "open") return ["received", "in_progress", "ready"].includes(o.status);
    return o.status === statusFilter;
  });

  const submitOutcome = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOrder) return;
    setSaving(true);
    try {
      await api.updateOrderOutcome(selectedOrder.id, {
        status: outcomeStatus,
        actual_date: actualDate,
        cause,
        tailor_name: tailorName || selectedOrder.assigned_staff_name || undefined,
      });
      setSelectedOrder(null);
      setCause("");
      await load();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header + Reliability Score */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white rounded-2xl border border-[#e8dfd3] p-5">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Orders &amp; Promise Board</h2>
          <p className="text-sm text-[#6c6057] mt-1">
            Track open promises, spot delivery risk early, and capture real outcomes so Hindsight learns.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-[#eef6f5] border border-[#cce4e0] px-4 py-2.5 text-right">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-[#0f6e62] block">
              Promise Reliability
            </span>
            <span className="text-2xl font-bold text-[#0b4f47]">
              {data?.promise_reliability_score !== null && data?.promise_reliability_score !== undefined
                ? `${data.promise_reliability_score}%`
                : "N/A"}
            </span>
            {data && (
              <span className="text-[11px] text-[#0f6e62] block">
                {data.total_on_time}/{data.total_completed} on time
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={load}
            className="p-2.5 rounded-xl border border-[#e8dfd3] bg-[#faf7f2] hover:bg-[#efe6d8] cursor-pointer"
            title="Refresh"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
          </button>
        </div>
      </div>

      {/* Status Filter Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          ["open", "Open Promises"],
          ["received", "Received"],
          ["in_progress", "In Progress"],
          ["ready", "Ready"],
          ["late", "Late"],
          ["returned", "Returned"],
          ["delivered", "Delivered"],
          ["all", "All Orders"],
        ].map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setStatusFilter(key)}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold transition cursor-pointer ${
              statusFilter === key
                ? "bg-[#1f1a17] text-white"
                : "bg-white border border-[#e8dfd3] text-[#4a4039] hover:bg-[#faf7f2]"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Orders Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {filteredOrders.map((ord) => {
          const riskPill =
            ord.risk_badge === "high"
              ? "bg-red-100 text-red-900 border-red-200"
              : ord.risk_badge === "medium"
              ? "bg-amber-100 text-amber-900 border-amber-200"
              : "bg-emerald-100 text-emerald-900 border-emerald-200";
          return (
            <div
              key={ord.id}
              className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3 shadow-xs flex flex-col justify-between"
            >
              <div className="space-y-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <Link
                      href={`/customers/${ord.customer_id}`}
                      className="text-base font-bold hover:text-[#0f6e62] underline-offset-2 hover:underline"
                    >
                      {ord.customer_name}
                    </Link>
                    <p className="text-xs text-[#6c6057] capitalize">
                      {ord.embellishment !== "none" ? `${ord.embellishment} embroidery · ` : ""}
                      {ord.fabric} {ord.item_type} ({ord.occasion})
                    </p>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold border ${riskPill}`}>
                      {ord.risk_badge.toUpperCase()}
                    </span>
                    <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-[#faf7f2] border border-[#e8dfd3] uppercase">
                      {ord.status.replace("_", " ")}
                    </span>
                  </div>
                </div>

                {ord.modifications && (
                  <p className="text-xs bg-[#faf7f2] rounded-lg px-3 py-1.5 text-[#3e352f] border border-[#efe6d8]">
                    Notes: {ord.modifications}
                  </p>
                )}

                <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[#6c6057]">
                  <span>
                    Promised: <strong className="text-[#1f1a17]">{ord.promised_date}</strong>
                  </span>
                  {ord.delivered_date && (
                    <span>
                      Actual: <strong className="text-[#1f1a17]">{ord.delivered_date}</strong>
                    </span>
                  )}
                  {ord.assigned_staff_name && <span>Tailor: {ord.assigned_staff_name}</span>}
                </div>

                {ord.risk_reason && (
                  <p className="text-xs text-[#8a4714] flex items-center gap-1.5">
                    <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
                    <span>{ord.risk_reason}</span>
                  </p>
                )}
              </div>

              <div className="pt-3 border-t border-[#efe6d8] flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() =>
                      speakText(
                        `${ord.customer_name}, ${ord.fabric} ${ord.item_type}. Status ${ord.status.replace("_", " ")}. Promised date ${ord.promised_date}. ${ord.risk_reason || ""}`,
                        lang
                      )
                    }
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-[#eef6f5] text-[#0f6e62] text-xs font-bold cursor-pointer"
                  >
                    <Volume2 className="w-3.5 h-3.5" /> Hear
                  </button>
                  <Link
                    href={`/promise/${ord.public_token}`}
                    target="_blank"
                    className="inline-flex items-center gap-1 text-xs font-semibold text-[#0f6e62] hover:underline"
                  >
                    Customer Link <ExternalLink className="w-3 h-3" />
                  </Link>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    setSelectedOrder(ord);
                    setOutcomeStatus(ord.status === "late" ? "late" : "delivered");
                    setTailorName(ord.assigned_staff_name || "");
                    setCause("");
                  }}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#1f1a17] hover:bg-[#382f2a] text-white text-xs font-bold cursor-pointer"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>{t.markDelivered}</span>
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {filteredOrders.length === 0 && !loading && (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-10 text-center text-sm text-[#6c6057]">
          No orders in this filter.
        </div>
      )}

      {/* Outcome Capture Modal */}
      {selectedOrder && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <form
            onSubmit={submitOutcome}
            className="bg-white rounded-2xl border border-[#e8dfd3] max-w-lg w-full p-6 space-y-4 shadow-xl"
          >
            <div>
              <h3 className="text-lg font-bold">Record Outcome — {selectedOrder.customer_name}</h3>
              <p className="text-xs text-[#6c6057]">
                {selectedOrder.fabric} {selectedOrder.item_type} (Promised {selectedOrder.promised_date})
              </p>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {(["ready", "delivered", "late", "returned"] as const).map((st) => (
                <button
                  key={st}
                  type="button"
                  onClick={() => setOutcomeStatus(st)}
                  className={`py-2.5 rounded-xl text-xs font-bold border cursor-pointer ${
                    outcomeStatus === st
                      ? "bg-[#0f6e62] text-white border-[#0f6e62]"
                      : "bg-[#faf7f2] text-[#1f1a17] border-[#e8dfd3]"
                  }`}
                >
                  {STATUS_BADGE_ICONS[st] || st}
                </button>
              ))}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold mb-1">Actual Date</label>
                <input
                  type="date"
                  value={actualDate}
                  onChange={(e) => setActualDate(e.target.value)}
                  className="w-full rounded-xl border border-[#d7cbbd] px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Tailor</label>
                <select
                  value={tailorName}
                  onChange={(e) => setTailorName(e.target.value)}
                  className="w-full rounded-xl border border-[#d7cbbd] px-3 py-2 text-sm bg-white"
                >
                  <option value="">Select tailor</option>
                  {staff.map((st) => (
                    <option key={st.id} value={st.name}>
                      {st.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1.5">
                Cause / Customer Feedback (retained in Hindsight memory)
              </label>
              <div className="flex flex-wrap gap-1.5 mb-2">
                {QUICK_CAUSES.map((qc) => (
                  <button
                    key={qc.text}
                    type="button"
                    onClick={() => setCause(qc.text)}
                    className="px-3 py-1.5 rounded-xl bg-[#faf7f2] hover:bg-[#efe6d8] border border-[#e8dfd3] text-xs font-semibold cursor-pointer"
                  >
                    {qc.icon} {qc.text}
                  </button>
                ))}
              </div>
              <textarea
                rows={2}
                value={cause}
                onChange={(e) => setCause(e.target.value)}
                placeholder="e.g. Embroidery vendor delayed 3 days; sleeves fit well"
                className="w-full rounded-xl border border-[#d7cbbd] px-3 py-2 text-sm"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setSelectedOrder(null)}
                className="px-4 py-2 rounded-xl border border-[#d7cbbd] text-xs font-semibold cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="px-5 py-2 rounded-xl bg-[#0f6e62] text-white text-xs font-bold cursor-pointer disabled:opacity-50"
              >
                {saving ? "Saving & Retaining..." : "Save Outcome"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
