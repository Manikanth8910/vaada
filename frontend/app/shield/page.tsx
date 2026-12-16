"use client";

import React, { useEffect, useState } from "react";
import { AlertOctagon, CheckCircle2, Plus, RefreshCw, ShieldCheck, Volume2 } from "lucide-react";
import { api } from "@/lib/api";
import { speakText } from "@/lib/speech";
import { useVaada } from "@/components/VaadaProvider";
import type { ShopShieldResponse } from "@/lib/types";

export default function ShopShieldPage() {
  const { shopId, lang, t } = useVaada();
  const [data, setData] = useState<ShopShieldResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [showAdd, setShowAdd] = useState(false);

  const todayStr = new Date().toISOString().slice(0, 10);
  const [entryType, setEntryType] = useState("daily_settlement");
  const [partyName, setPartyName] = useState("");
  const [refCode, setRefCode] = useState("");
  const [expectedAmt, setExpectedAmt] = useState(2000);
  const [actualAmt, setActualAmt] = useState(1500);
  const [qtyInv, setQtyInv] = useState(1);
  const [qtyRec, setQtyRec] = useState(1);
  const [notes, setNotes] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      setData(await api.shield(shopId));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [shopId]);

  const handleScan = async () => {
    setScanning(true);
    try {
      setData(await api.scanShield(shopId));
    } finally {
      setScanning(false);
    }
  };

  const handleResolve = async (alertId: string, status: "resolved" | "false_alarm") => {
    await api.resolveShieldAlert(
      alertId,
      status,
      status === "resolved" ? "Verified and corrected by shop owner" : "Marked expected exception"
    );
    await load();
  };

  const handleAddEntry = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!partyName.trim()) return;
    const updated = await api.addShieldEntry({
      shop_id: shopId,
      entry_date: todayStr,
      entry_type: entryType,
      party_name: partyName,
      reference_code: refCode,
      expected_amount_inr: expectedAmt,
      actual_amount_inr: actualAmt,
      payment_mode: "upi",
      quantity_invoiced: qtyInv,
      quantity_received: qtyRec,
      notes,
    });
    setData(updated);
    setShowAdd(false);
    setPartyName("");
    setRefCode("");
    setNotes("");
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <ShieldCheck className="w-6 h-6 text-[#0f6e62]" />
            <span>{t.shieldTitle}</span>
          </h2>
          <p className="text-sm text-[#6c6057] mt-1">
            Finds missing cash/UPI, double payments, short supplier stock, and billing mistakes.
          </p>
        </div>

        <div className="flex flex-wrap gap-2 shrink-0">
          {data && (
            <button
              type="button"
              onClick={() => {
                const top = data.alerts.filter((a) => a.status === "open").slice(0, 2).map((a) => a.title).join(". ");
                const msg =
                  lang === "hi"
                    ? `${data.open_exposure_inr} रुपये का हिसाब गड़बड़ मिला है। ${top}`
                    : lang === "te"
                    ? `మొత్తం ${data.open_exposure_inr} రూపాయల తేడా కనిపించింది. ${top}`
                    : `Found ₹${data.open_exposure_inr} in open money alerts. ${top}`;
                speakText(msg, lang);
              }}
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-[#eef6f5] text-[#0f6e62] text-xs font-bold cursor-pointer"
            >
              <Volume2 className="w-4 h-4" />
              <span>{t.hearAdvice}</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => setShowAdd((v) => !v)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl border border-[#d7cbbd] bg-[#faf7f2] text-xs font-bold cursor-pointer"
          >
            <Plus className="w-4 h-4" /> Add Entry
          </button>
          <button
            type="button"
            onClick={handleScan}
            disabled={scanning}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0f6e62] hover:bg-[#0c594f] text-white text-xs font-bold cursor-pointer"
          >
            <RefreshCw className={`w-4 h-4 ${scanning ? "animate-spin" : ""}`} />
            <span>Scan Losses</span>
          </button>
        </div>
      </div>

      {showAdd && (
        <form onSubmit={handleAddEntry} className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3 text-xs">
          <h3 className="font-bold text-sm">Record Transaction / Invoice for Anomaly Check</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <select
              value={entryType}
              onChange={(e) => setEntryType(e.target.value)}
              className="rounded-xl border border-[#d7cbbd] px-3 py-2 bg-white"
            >
              <option value="daily_settlement">Daily Cash/UPI Settlement</option>
              <option value="supplier_invoice">Supplier Invoice</option>
              <option value="customer_refund">Customer Refund</option>
              <option value="billing_entry">Customer Billing Entry</option>
            </select>
            <input
              value={partyName}
              onChange={(e) => setPartyName(e.target.value)}
              placeholder="Party / Counter name"
              required
              className="rounded-xl border border-[#d7cbbd] px-3 py-2"
            />
            <input
              value={refCode}
              onChange={(e) => setRefCode(e.target.value)}
              placeholder="Invoice / Bill ref (e.g. SSM-402)"
              className="rounded-xl border border-[#d7cbbd] px-3 py-2"
            />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <label className="block">
              <span className="text-[#6c6057]">Expected INR</span>
              <input
                type="number"
                value={expectedAmt}
                onChange={(e) => setExpectedAmt(Number(e.target.value) || 0)}
                className="w-full mt-1 rounded-xl border border-[#d7cbbd] px-3 py-2"
              />
            </label>
            <label className="block">
              <span className="text-[#6c6057]">Actual INR</span>
              <input
                type="number"
                value={actualAmt}
                onChange={(e) => setActualAmt(Number(e.target.value) || 0)}
                className="w-full mt-1 rounded-xl border border-[#d7cbbd] px-3 py-2"
              />
            </label>
            <label className="block">
              <span className="text-[#6c6057]">Qty Invoiced</span>
              <input
                type="number"
                value={qtyInv}
                onChange={(e) => setQtyInv(Number(e.target.value) || 0)}
                className="w-full mt-1 rounded-xl border border-[#d7cbbd] px-3 py-2"
              />
            </label>
            <label className="block">
              <span className="text-[#6c6057]">Qty Received</span>
              <input
                type="number"
                value={qtyRec}
                onChange={(e) => setQtyRec(Number(e.target.value) || 0)}
                className="w-full mt-1 rounded-xl border border-[#d7cbbd] px-3 py-2"
              />
            </label>
          </div>
          <input
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Optional explanation note..."
            className="w-full rounded-xl border border-[#d7cbbd] px-3 py-2"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setShowAdd(false)} className="px-3.5 py-2 rounded-xl border border-[#d7cbbd]">
              Cancel
            </button>
            <button type="submit" className="px-4 py-2 rounded-xl bg-[#0f6e62] text-white font-bold cursor-pointer">
              Save &amp; Scan
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 text-sm text-[#6c6057]">
          Scanning shop transactions for discrepancies...
        </div>
      ) : data ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-white rounded-2xl border border-red-200 p-5">
              <span className="text-xs text-[#6c6057] font-semibold">Open Leakage Exposure</span>
              <div className="text-3xl font-bold text-red-800 mt-1">
                ₹{data.open_exposure_inr.toLocaleString("en-IN")}
              </div>
            </div>
            <div className="bg-white rounded-2xl border border-emerald-200 p-5">
              <span className="text-xs text-[#6c6057] font-semibold">Resolved / Recovered</span>
              <div className="text-3xl font-bold text-[#0f6e62] mt-1">
                ₹{data.recovered_inr.toLocaleString("en-IN")}
              </div>
            </div>
            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5">
              <span className="text-xs text-[#6c6057] font-semibold">Total Explainable Alerts</span>
              <div className="text-3xl font-bold mt-1">{data.alerts.length}</div>
            </div>
          </div>

          {/* Historical Discrepancy Summary & Refund Monitor */}
          {data.discrepancy_summary && data.discrepancy_summary.length > 0 && (
            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-bold">Historical Discrepancy Analysis</h3>
                {data.refund_pattern && (
                  <span
                    className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${
                      data.refund_pattern.unusual_refund_pattern
                        ? "bg-amber-100 text-amber-900"
                        : "bg-emerald-100 text-emerald-900"
                    }`}
                  >
                    Refund Monitor: {data.refund_pattern.refund_count} refund(s) · ₹{data.refund_pattern.refund_total_inr}
                  </span>
                )}
              </div>
              <div className="flex flex-wrap gap-2 text-xs">
                {data.discrepancy_summary.map((item) => (
                  <span
                    key={item.alert_type}
                    className="px-3 py-1.5 rounded-xl bg-[#faf7f2] border border-[#e8dfd3] font-semibold"
                  >
                    {item.alert_type.replace(/_/g, " ")}: {item.count}x (₹{item.total_inr.toLocaleString("en-IN")})
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Alerts List */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold uppercase tracking-wider text-[#b85d19]">
              Explainable Loss Alerts
            </h3>
            {data.alerts.length === 0 ? (
              <div className="bg-white rounded-2xl border border-[#e8dfd3] p-6 text-sm text-[#6c6057]">
                No discrepancies detected in this shop.
              </div>
            ) : (
              data.alerts.map((al) => (
                <div
                  key={al.id}
                  className={`rounded-2xl border p-5 space-y-2.5 ${
                    al.status === "open"
                      ? "bg-red-50/70 border-red-200"
                      : "bg-white border-[#e8dfd3] opacity-85"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      {al.status === "open" ? (
                        <AlertOctagon className="w-4 h-4 text-red-700" />
                      ) : (
                        <CheckCircle2 className="w-4 h-4 text-[#0f6e62]" />
                      )}
                      <h4 className="font-bold text-sm">{al.title}</h4>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-white border border-[#e8dfd3]">
                        Est. ₹{al.estimated_loss_inr.toLocaleString("en-IN")}
                      </span>
                      <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase bg-white border border-[#d7cbbd]">
                        {al.status.replace("_", " ")}
                      </span>
                    </div>
                  </div>

                  <p className="text-xs text-[#2e2722]">{al.explanation}</p>

                  {al.status === "open" ? (
                    <div className="flex flex-wrap gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => handleResolve(al.id, "resolved")}
                        className="px-3.5 py-1.5 rounded-xl bg-[#0f6e62] text-white text-xs font-bold cursor-pointer"
                      >
                        Mark Resolved &amp; Retain
                      </button>
                      <button
                        type="button"
                        onClick={() => handleResolve(al.id, "false_alarm")}
                        className="px-3.5 py-1.5 rounded-xl bg-white border border-[#d7cbbd] text-xs font-semibold cursor-pointer"
                      >
                        Expected / False Alarm
                      </button>
                    </div>
                  ) : (
                    al.resolved_note && <p className="text-[11px] text-[#0f6e62]">Resolution: {al.resolved_note}</p>
                  )}
                </div>
              ))
            )}
          </div>

          {/* Recent Ledger Entries */}
          <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
            <h3 className="text-sm font-bold uppercase tracking-wider text-[#6c6057]">Audited Ledger Entries</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="border-b border-[#e8dfd3] text-[#6c6057]">
                    <th className="py-2 pr-3">Date</th>
                    <th className="py-2 pr-3">Type</th>
                    <th className="py-2 pr-3">Party / Ref</th>
                    <th className="py-2 pr-3">Expected vs Actual</th>
                    <th className="py-2 pr-3">Qty Inv / Rec</th>
                    <th className="py-2 pr-3">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#efe6d8]">
                  {data.entries.map((ent) => (
                    <tr key={ent.id}>
                      <td className="py-2 pr-3">{ent.entry_date}</td>
                      <td className="py-2 pr-3 uppercase font-semibold">{ent.entry_type.replace("_", " ")}</td>
                      <td className="py-2 pr-3">
                        <strong>{ent.party_name}</strong> {ent.reference_code ? `(${ent.reference_code})` : ""}
                      </td>
                      <td className="py-2 pr-3">
                        ₹{ent.expected_amount_inr} / <strong>₹{ent.actual_amount_inr}</strong>
                      </td>
                      <td className="py-2 pr-3">
                        {ent.quantity_invoiced} / {ent.quantity_received}
                      </td>
                      <td className="py-2 pr-3 text-[#6c6057]">{ent.notes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
