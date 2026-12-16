"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, Factory, Plus, RotateCcw, ShieldAlert, Volume2 } from "lucide-react";
import { api } from "@/lib/api";
import { speakText } from "@/lib/speech";
import { useVaada } from "@/components/VaadaProvider";
import type { ReturnIntelligenceResponse } from "@/lib/types";

export default function ReturnSensePage() {
  const { shopId, lang, t } = useVaada();
  const [data, setData] = useState<ReturnIntelligenceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);

  const [itemType, setItemType] = useState("blouse");
  const [fabric, setFabric] = useState("silk");
  const [reasonCategory, setReasonCategory] = useState("supplier_defect");
  const [supplierId, setSupplierId] = useState("");
  const [complaint, setComplaint] = useState("");
  const [prevention, setPrevention] = useState("");
  const [cost, setCost] = useState(500);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.returns(shopId);
      setData(res);
      if (res.suppliers.length > 0 && !supplierId) {
        setSupplierId(res.suppliers[0].supplier_id);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setSupplierId("");
    load();
  }, [shopId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!complaint.trim()) return;
    setSaving(true);
    try {
      await api.logReturn({
        shop_id: shopId,
        item_type: itemType,
        fabric,
        reason_category: reasonCategory,
        supplier_id: supplierId || null,
        complaint_text: complaint,
        preventive_action: prevention || "Inspect before cutting and verify customer fit notes.",
        rework_cost_inr: cost,
      });
      setShowForm(false);
      setComplaint("");
      setPrevention("");
      await load();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <RotateCcw className="w-6 h-6 text-[#b85d19]" />
            <span>{t.returnsTitle}</span>
          </h2>
          <p className="text-sm text-[#6c6057] mt-1">
            See which suppliers or fittings cause items to come back and how to stop repeats.
          </p>
        </div>

        <div className="flex flex-wrap gap-2 shrink-0">
          {data && (
            <button
              type="button"
              onClick={() => {
                const topSup = data.suppliers[0];
                const txt =
                  lang === "hi"
                    ? `${data.total_incidents} सामान वापस आए हैं, कुल नुकसान ${data.total_rework_cost_inr} रुपये। मुख्य कारण: ${topSup?.name || ""}`
                    : lang === "te"
                    ? `${data.total_incidents} వస్తువులు వెనక్కి వచ్చాయి, నష్టం ${data.total_rework_cost_inr} రూపాయలు.`
                    : `${data.total_incidents} returns costing ₹${data.total_rework_cost_inr}. Top check: ${topSup?.top_prevention || ""}`;
                speakText(txt, lang);
              }}
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-[#eef6f5] text-[#0f6e62] text-xs font-bold cursor-pointer"
            >
              <Volume2 className="w-4 h-4" />
              <span>{t.hearAdvice}</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => setShowForm((v) => !v)}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#b85d19] hover:bg-[#9c4d12] text-white text-xs font-bold cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Log Return</span>
          </button>
        </div>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
          <h3 className="font-bold text-sm">Record Return / Complaint (Retained in Hindsight)</h3>
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 text-xs">
            <input
              value={itemType}
              onChange={(e) => setItemType(e.target.value)}
              placeholder="Item (blouse, kurta...)"
              className="rounded-xl border border-[#d7cbbd] px-3 py-2"
            />
            <input
              value={fabric}
              onChange={(e) => setFabric(e.target.value)}
              placeholder="Fabric (silk, cotton...)"
              className="rounded-xl border border-[#d7cbbd] px-3 py-2"
            />
            <select
              value={reasonCategory}
              onChange={(e) => setReasonCategory(e.target.value)}
              className="rounded-xl border border-[#d7cbbd] px-3 py-2 bg-white"
            >
              <option value="sizing_fit">Sizing / Fit</option>
              <option value="supplier_defect">Supplier Defect</option>
              <option value="misleading_expectation">Misleading Expectation</option>
              <option value="care_installation">Care / Installation</option>
              <option value="late_delivery">Late Delivery</option>
            </select>
            <select
              value={supplierId}
              onChange={(e) => setSupplierId(e.target.value)}
              className="rounded-xl border border-[#d7cbbd] px-3 py-2 bg-white"
            >
              <option value="">No supplier</option>
              {(data?.suppliers || []).map((s) => (
                <option key={s.supplier_id} value={s.supplier_id}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <input
              value={complaint}
              onChange={(e) => setComplaint(e.target.value)}
              placeholder="What went wrong? e.g. Zari border snagged after 1 wash"
              required
              className="sm:col-span-2 rounded-xl border border-[#d7cbbd] px-3 py-2"
            />
            <input
              type="number"
              value={cost}
              onChange={(e) => setCost(Number(e.target.value) || 0)}
              placeholder="Rework cost INR"
              className="rounded-xl border border-[#d7cbbd] px-3 py-2"
            />
          </div>
          <input
            value={prevention}
            onChange={(e) => setPrevention(e.target.value)}
            placeholder="Preventive action to remember next time..."
            className="w-full rounded-xl border border-[#d7cbbd] px-3 py-2 text-xs"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="px-3.5 py-2 rounded-xl border border-[#d7cbbd] text-xs font-semibold cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-2 rounded-xl bg-[#0f6e62] text-white text-xs font-bold cursor-pointer"
            >
              {saving ? "Retaining..." : "Save & Retain Lesson"}
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 text-sm text-[#6c6057]">
          Analyzing return reasons and supplier history...
        </div>
      ) : data ? (
        <>
          {/* KPI Summary */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5">
              <span className="text-xs text-[#6c6057] font-semibold">Recorded Returns</span>
              <div className="text-3xl font-bold mt-1">{data.total_incidents}</div>
            </div>
            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5">
              <span className="text-xs text-[#6c6057] font-semibold">Rework &amp; Refund Cost</span>
              <div className="text-3xl font-bold text-[#b85d19] mt-1">
                ₹{data.total_rework_cost_inr.toLocaleString("en-IN")}
              </div>
            </div>
            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5">
              <span className="text-xs text-[#6c6057] font-semibold">Top Problem Profiles</span>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {data.top_problem_items.map((item) => (
                  <span
                    key={item.item}
                    className="px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-50 text-rose-900 border border-rose-200 capitalize"
                  >
                    {item.item} ({item.count})
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Recurring Dissatisfaction Detection */}
          {data.recurring_dissatisfaction_alerts && data.recurring_dissatisfaction_alerts.length > 0 && (
            <div className="rounded-2xl bg-rose-50 border border-rose-200 p-4 space-y-2">
              <h3 className="text-xs font-bold uppercase tracking-wider text-rose-900">
                Recurring Dissatisfaction Detected
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs">
                {data.recurring_dissatisfaction_alerts.map((al, idx) => (
                  <div key={idx} className="rounded-xl bg-white border border-rose-200 p-3 text-rose-950">
                    <strong className="uppercase text-[10px] tracking-wider text-rose-800 block">
                      {al.scope.replace("_", " ")} · {al.count}x
                    </strong>
                    <span>{al.summary}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Supplier Quality History */}
          <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
            <h3 className="text-base font-bold flex items-center gap-2">
              <Factory className="w-4 h-4 text-[#0f6e62]" />
              <span>Supplier Quality Scorecard</span>
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {data.suppliers.map((sup) => (
                <div key={sup.supplier_id} className="rounded-2xl border border-[#e8dfd3] bg-[#faf7f2] p-4 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <h4 className="font-bold text-sm">{sup.name}</h4>
                    <span
                      className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase ${
                        sup.risk_level === "high"
                          ? "bg-red-100 text-red-900"
                          : sup.risk_level === "medium"
                          ? "bg-amber-100 text-amber-900"
                          : "bg-emerald-100 text-emerald-900"
                      }`}
                    >
                      {sup.risk_level} risk
                    </span>
                  </div>
                  <p className="text-xs text-[#6c6057]">
                    {sup.city} · {sup.incident_count} incident(s) · ₹{sup.rework_cost_inr} rework
                  </p>
                  <p className="text-xs text-[#3e352f]">{sup.notes}</p>
                  <div className="rounded-xl bg-white border border-[#e8dfd3] p-2.5 text-[11px] font-semibold text-[#0b4f47]">
                    Action: {sup.top_prevention}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Preventive Recommendations & Incident Log */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="bg-[#eef6f5] rounded-2xl border border-[#cce4e0] p-5 space-y-2.5">
              <h3 className="text-sm font-bold uppercase tracking-wider text-[#0f6e62] flex items-center gap-1.5">
                <ShieldAlert className="w-4 h-4" /> Preventive Playbook
              </h3>
              <ul className="space-y-2 text-xs text-[#0b4f47] list-disc pl-4">
                {data.recommendations.map((rec, i) => (
                  <li key={i}>{rec}</li>
                ))}
              </ul>
            </div>

            <div className="lg:col-span-2 bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
              <h3 className="text-sm font-bold uppercase tracking-wider text-[#6c6057]">
                Return &amp; Complaint Memory Log
              </h3>
              <div className="space-y-2.5">
                {data.incidents.map((inc) => (
                  <div key={inc.id} className="rounded-xl border border-[#efe6d8] bg-[#faf7f2] p-3.5 space-y-1">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <span className="font-bold">
                        {inc.customer_name} · <span className="capitalize">{inc.fabric} {inc.item_type}</span>
                      </span>
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-rose-100 text-rose-900 text-[10px] font-bold uppercase">
                        <AlertTriangle className="w-3 h-3" /> {inc.reason_category.replace("_", " ")}
                      </span>
                    </div>
                    <p className="text-xs text-[#1f1a17]">{inc.complaint_text}</p>
                    <p className="text-[11px] text-[#0f6e62] font-semibold">
                      Preventive lesson: {inc.preventive_action}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
