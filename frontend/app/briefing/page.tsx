"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Copy, ShieldAlert, Sun, Volume2 } from "lucide-react";
import { api } from "@/lib/api";
import { speakText } from "@/lib/speech";
import { useVaada } from "@/components/VaadaProvider";
import type { BriefingResponse } from "@/lib/types";

export default function BriefingPage() {
  const { shopId, lang, t } = useVaada();
  const [briefing, setBriefing] = useState<BriefingResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    api
      .briefing(shopId)
      .then(setBriefing)
      .finally(() => setLoading(false));
  }, [shopId]);

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="h-11 w-11 rounded-xl bg-amber-100 text-[#b85d19] flex items-center justify-center shrink-0">
            <Sun className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-2xl font-bold tracking-tight">{t.briefingTitle}</h2>
            <p className="text-sm text-[#6c6057] mt-0.5">
              Orders needing attention today ({briefing?.as_of || "—"}).
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => {
              if (!briefing) return;
              const top = briefing.items.slice(0, 3).map((it) => `${it.customer_name} ${it.item_type} (${it.risk} risk)`).join(", ");
              const summary =
                lang === "hi"
                  ? `आज ${briefing.at_risk_count} ऑर्डर खतरे में हैं: ${top}`
                  : lang === "te"
                  ? `ఈరోజు ${briefing.at_risk_count} ఆర్డర్లు ప్రమాదంలో ఉన్నాయి: ${top}`
                  : `${briefing.at_risk_count} orders at risk today: ${top}`;
              speakText(summary, lang);
            }}
            className="inline-flex items-center gap-1.5 px-4 py-3 rounded-xl bg-[#0f6e62] text-white text-xs font-bold cursor-pointer"
          >
            <Volume2 className="w-4 h-4" />
            <span>{t.hearBriefing}</span>
          </button>
          <div className="rounded-xl bg-red-50 border border-red-200 px-4 py-2 text-center">
            <span className="text-2xl font-bold text-red-900">{briefing?.at_risk_count ?? "—"}</span>
            <span className="block text-[11px] font-semibold uppercase tracking-wider text-red-800">
              At Risk
            </span>
          </div>
        </div>
      </div>

      {briefing?.market_context_notes && briefing.market_context_notes.length > 0 && (
        <div className="rounded-2xl bg-sky-50 border border-sky-200 p-4 space-y-1.5 text-xs text-sky-950">
          <div className="font-bold uppercase tracking-wider text-[11px] text-sky-900">
            BazaarBrain Local Market Context Active Today
          </div>
          {briefing.market_context_notes.map((note, idx) => (
            <p key={idx}>{note}</p>
          ))}
        </div>
      )}

      {loading ? (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 text-sm text-[#6c6057]">
          Scanning open promises and recalling customer/vendor history...
        </div>
      ) : (
        <div className="space-y-3.5">
          {(briefing?.items || []).map((item) => {
            const pill =
              item.risk === "high"
                ? "bg-red-100 text-red-900 border-red-300"
                : item.risk === "medium"
                ? "bg-amber-100 text-amber-900 border-amber-300"
                : "bg-emerald-100 text-emerald-900 border-emerald-300";

            return (
              <div
                key={item.order_id}
                className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3 shadow-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-base font-bold">
                      {item.customer_name} — <span className="capitalize">{item.fabric} {item.item_type}</span>
                    </h3>
                    <p className="text-xs text-[#6c6057]">
                      Promised {item.promised_date} ({item.days_remaining < 0
                        ? `${Math.abs(item.days_remaining)}d overdue`
                        : item.days_remaining === 0
                        ? "Due today"
                        : `in ${item.days_remaining} day(s)`}
                      ) · Status: {item.status.replace("_", " ")}
                    </p>
                  </div>
                  <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border ${pill}`}>
                    {item.risk === "high" ? (
                      <ShieldAlert className="w-3.5 h-3.5" />
                    ) : item.risk === "medium" ? (
                      <AlertTriangle className="w-3.5 h-3.5" />
                    ) : (
                      <CheckCircle2 className="w-3.5 h-3.5" />
                    )}
                    {item.risk.toUpperCase()} RISK
                  </span>
                </div>

                <ul className="space-y-1 text-xs text-[#3e352f] list-disc pl-5">
                  {item.reasons.map((r, idx) => (
                    <li key={idx}>{r}</li>
                  ))}
                </ul>

                <div className="rounded-xl bg-[#faf7f2] border border-[#e8dfd3] px-3.5 py-2.5 text-xs font-semibold text-[#0b4f47]">
                  Next Action: {item.suggested_action}
                </div>

                {item.whatsapp_followup_draft && (
                  <div className="rounded-xl bg-[#eef6f5] border border-[#cce4e0] p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 text-xs">
                    <div className="text-[#0b4f47]">
                      <strong className="block text-[11px] uppercase tracking-wider text-[#0f6e62]">
                        Smart WhatsApp Follow-Up Draft
                      </strong>
                      <span>{item.whatsapp_followup_draft}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        navigator.clipboard?.writeText(item.whatsapp_followup_draft || "");
                        setCopiedId(item.order_id);
                        setTimeout(() => setCopiedId(null), 2000);
                      }}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-[#cce4e0] font-bold text-[#0f6e62] shrink-0 cursor-pointer"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      <span>{copiedId === item.order_id ? "Copied!" : "Copy Message"}</span>
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
