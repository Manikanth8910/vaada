"use client";

import React, { useEffect, useState } from "react";
import { Check, Scale, Sparkles, X } from "lucide-react";
import { api } from "@/lib/api";
import { useVaada } from "@/components/VaadaProvider";
import type { RuleItem } from "@/lib/types";

export default function RulesPage() {
  const { shopId, t } = useVaada();
  const [rules, setRules] = useState<RuleItem[]>([]);
  const [editingText, setEditingText] = useState<Record<string, string>>({});
  const [reflectSummary, setReflectSummary] = useState<string | null>(null);
  const [reflecting, setReflecting] = useState(false);

  const load = async () => {
    const res = await api.rules(shopId);
    setRules(res);
  };

  useEffect(() => {
    setReflectSummary(null);
    load();
  }, [shopId]);

  const handleReflect = async () => {
    setReflecting(true);
    try {
      const res = await api.reflect(shopId);
      setReflectSummary(`${res.summary} (${res.memory_mode})`);
      await load();
    } finally {
      setReflecting(false);
    }
  };

  const handleDecision = async (rule: RuleItem, status: "approved" | "rejected") => {
    const customText = editingText[rule.id];
    await api.patchRule(rule.id, {
      status,
      ...(customText && customText !== rule.text ? { text: customText } : {}),
    });
    await load();
  };

  const proposed = rules.filter((r) => r.status === "proposed");
  const approved = rules.filter((r) => r.status === "approved");
  const rejected = rules.filter((r) => r.status === "rejected");

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Scale className="w-6 h-6 text-[#0f6e62]" />
            <span>Shop Rules (Reflect → Owner Approval)</span>
          </h2>
          <p className="text-sm text-[#6c6057] mt-1">
            Hindsight reflects on delays and returns to propose rules. Approved rules automatically protect future promises.
          </p>
        </div>

        <button
          type="button"
          onClick={handleReflect}
          disabled={reflecting}
          className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-[#b85d19] hover:bg-[#9c4d12] text-white text-sm font-bold shadow-xs cursor-pointer disabled:opacity-50 shrink-0"
        >
          <Sparkles className={`w-4 h-4 ${reflecting ? "animate-spin" : ""}`} />
          <span>{reflecting ? "Reflecting..." : t.learnWeek}</span>
        </button>
      </div>

      {reflectSummary && (
        <div className="rounded-2xl bg-[#eef6f5] border border-[#cce4e0] p-4 text-sm text-[#0b4f47]">
          <strong>Reflection Synthesis:</strong> {reflectSummary}
        </div>
      )}

      {/* Proposed Rules */}
      <section className="space-y-3">
        <h3 className="text-sm font-bold uppercase tracking-wider text-[#b85d19]">
          Proposed Rules ({proposed.length})
        </h3>
        {proposed.length === 0 ? (
          <div className="bg-white rounded-2xl border border-[#e8dfd3] p-6 text-sm text-[#6c6057]">
            No pending proposed rules. Click &ldquo;{t.learnWeek}&rdquo; to synthesize patterns from Hindsight memory.
          </div>
        ) : (
          proposed.map((rule) => (
            <div key={rule.id} className="bg-[#fdf8f3] rounded-2xl border border-[#f0dcc8] p-5 space-y-3">
              <textarea
                rows={2}
                value={editingText[rule.id] ?? rule.text}
                onChange={(e) => setEditingText((p) => ({ ...p, [rule.id]: e.target.value }))}
                className="w-full rounded-xl border border-[#e0cbb2] bg-white px-3.5 py-2 text-sm font-semibold"
              />
              <p className="text-xs text-[#6c6057]">{rule.rationale}</p>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-[11px] text-[#8a4714]">
                  Supported by {rule.source_memory_refs.length} memory reference(s)
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleDecision(rule, "rejected")}
                    className="inline-flex items-center gap-1 px-4 py-2 rounded-xl bg-white border border-[#d7cbbd] text-xs font-bold cursor-pointer"
                  >
                    <X className="w-3.5 h-3.5" /> {t.rejectRule}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDecision(rule, "approved")}
                    className="inline-flex items-center gap-1 px-4 py-2 rounded-xl bg-[#0f6e62] text-white text-xs font-bold cursor-pointer"
                  >
                    <Check className="w-3.5 h-3.5" /> {t.approveRule}
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
      </section>

      {/* Approved Rules */}
      <section className="space-y-3">
        <h3 className="text-sm font-bold uppercase tracking-wider text-[#0f6e62]">
          Active Approved Rules ({approved.length})
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {approved.map((rule) => (
            <div key={rule.id} className="bg-white rounded-2xl border border-emerald-200 p-4 space-y-1.5">
              <p className="text-sm font-bold text-[#0b4f47]">{rule.text}</p>
              <p className="text-xs text-[#6c6057]">{rule.rationale}</p>
            </div>
          ))}
        </div>
      </section>

      {rejected.length > 0 && (
        <section className="space-y-2">
          <h3 className="text-xs font-bold uppercase tracking-wider text-[#6c6057]">
            Rejected ({rejected.length})
          </h3>
          {rejected.map((rule) => (
            <div key={rule.id} className="bg-white/60 rounded-xl border border-[#e8dfd3] p-3 text-xs text-[#6c6057]">
              {rule.text}
            </div>
          ))}
        </section>
      )}
    </div>
  );
}
