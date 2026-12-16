"use client";

import React, { useEffect, useState } from "react";
import { ArrowRight, Brain, Database, Layers, RefreshCw, ShieldCheck, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { useVaada } from "@/components/VaadaProvider";
import type { BankIsolationItem, DatasetsResponse } from "@/lib/types";

export default function HindsightArchitecturePage() {
  const { health } = useVaada();
  const [banks, setBanks] = useState<BankIsolationItem[]>([]);
  const [datasets, setDatasets] = useState<DatasetsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.bankIsolation(), api.datasets()])
      .then(([b, d]) => {
        setBanks(b);
        setDatasets(d);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Layers className="w-6 h-6 text-[#0f6e62]" />
            <span>How Vaada Uses Hindsight Memory</span>
          </h2>
          <p className="text-sm text-[#6c6057] mt-1">
            Stateless chatbots record orders and forget why promises fail. Vaada separates exact facts (PostgreSQL), deterministic math (Calibration), and experience memory (Hindsight).
          </p>
        </div>
        <div className="rounded-xl bg-[#faf7f2] border border-[#e8dfd3] px-4 py-2.5 text-xs">
          <div className="font-bold">
            Hindsight: {health?.hindsight?.online ? "Connected" : "Offline Fallback Mode"}
          </div>
          <div className="text-[#6c6057]">
            Groq Model: {health?.groq_model || "openai/gpt-oss-120b"} ({health?.groq_configured ? "key set" : "fallback active"})
          </div>
        </div>
      </div>

      {/* Retain -> Recall -> Reflect */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-2">
          <div className="h-9 w-9 rounded-xl bg-[#eef6f5] text-[#0f6e62] flex items-center justify-center">
            <Database className="w-4 h-4" />
          </div>
          <h3 className="font-bold text-base">1. Retain (Write Experience)</h3>
          <p className="text-xs text-[#4a4039] leading-relaxed">
            Every promise made, late delivery cause, return complaint, customer sleeve/neckline preference, and owner rule approval is retained via <code className="font-mono">aretain()</code> with customer/order metadata.
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-2">
          <div className="h-9 w-9 rounded-xl bg-[#fdf8f3] text-[#b85d19] flex items-center justify-center">
            <Brain className="w-4 h-4" />
          </div>
          <h3 className="font-bold text-base">2. Recall (Before Every Promise)</h3>
          <p className="text-xs text-[#4a4039] leading-relaxed">
            Before quoting a date in Chat Intake, Customer Cards, or Morning Briefing, Vaada calls <code className="font-mono">arecall()</code> to retrieve similar items, vendor bottlenecks, and customer fit history with explicit citations.
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-2">
          <div className="h-9 w-9 rounded-xl bg-amber-100 text-amber-900 flex items-center justify-center">
            <Sparkles className="w-4 h-4" />
          </div>
          <h3 className="font-bold text-base">3. Reflect (Synthesize Shop Rules)</h3>
          <p className="text-xs text-[#4a4039] leading-relaxed">
            Clicking &ldquo;Learn from this week&rdquo; runs <code className="font-mono">areflect()</code> with a structured schema to turn recurring vendor delays and fit errors into owner-approved shop rules.
          </p>
        </div>
      </div>

      {/* Bank Isolation Proof */}
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-[#0f6e62]" />
          <h3 className="text-lg font-bold">Per-Shop Memory Bank Isolation</h3>
        </div>
        <p className="text-xs text-[#6c6057]">
          Each shop owns a dedicated Hindsight memory bank so one boutique&apos;s customer preferences and vendor delays never leak into another shop. Switch the active shop in the sidebar to verify live isolation.
        </p>

        {loading ? (
          <div className="text-xs text-[#6c6057]">Loading bank metrics...</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {banks.map((b) => (
              <div key={b.shop_id} className="rounded-2xl border border-[#e8dfd3] bg-[#faf7f2] p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="font-bold text-sm">{b.shop_name} ({b.city})</h4>
                    <code className="text-[11px] font-mono text-[#0f6e62]">{b.hindsight_bank_id}</code>
                  </div>
                  <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-white border border-[#d7cbbd]">
                    {b.memory_count} memories
                  </span>
                </div>
                <div className="flex gap-3 text-xs text-[#6c6057]">
                  <span>{b.order_count} orders</span>
                  <span>{b.approved_rule_count} approved rules</span>
                </div>
                {b.sample_memory && (
                  <p className="text-xs bg-white rounded-xl border border-[#efe6d8] p-2.5 text-[#3e352f]">
                    Sample memory: &ldquo;{b.sample_memory}&rdquo;
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Division of Responsibility */}
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
        <h3 className="text-base font-bold">Division of Responsibility &amp; Error Resilience</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <div className="rounded-xl bg-[#faf7f2] p-3 border border-[#e8dfd3]">
            <strong className="block mb-1">PostgreSQL</strong>
            Exact source of truth for dates, statuses, money, and idempotency keys.
          </div>
          <div className="rounded-xl bg-[#faf7f2] p-3 border border-[#e8dfd3]">
            <strong className="block mb-1">Stats Calibration</strong>
            Pure deterministic math (median, P80, widening, suppressing % if n &lt; 3).
          </div>
          <div className="rounded-xl bg-[#faf7f2] p-3 border border-[#e8dfd3]">
            <strong className="block mb-1">Hindsight</strong>
            Retain/Recall/Reflect + Memory Inspector edit/delete with offline fallback.
          </div>
          <div className="rounded-xl bg-[#faf7f2] p-3 border border-[#e8dfd3]">
            <strong className="block mb-1">Groq Tool Calling</strong>
            <code className="font-mono">openai/gpt-oss-120b</code> &amp; <code className="font-mono">qwen/qwen3-32b</code> with malformed tool-call recovery.
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2 pt-2 text-xs text-[#6c6057]">
          <RefreshCw className="w-3.5 h-3.5 text-[#0f6e62]" />
          <span>Supports both self-hosted Hindsight Docker and Hindsight Cloud (<code className="font-mono">ui.hindsight.vectorize.io</code>).</span>
          <ArrowRight className="w-3.5 h-3.5" />
          <span>See <code className="font-mono">docs/SUBMISSION_CHECKLIST.md</code> for Band AI desktop &amp; content deliverables.</span>
        </div>
      </div>

      {/* External Dataset Benchmarks */}
      {datasets && (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
          <h3 className="text-base font-bold">Public Dataset Benchmarks &amp; Open Data Feeds</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl bg-[#faf7f2] border border-[#e8dfd3] p-3.5 space-y-1.5">
              <strong className="block">HuggingFace ReturnSense Benchmark ({datasets.benchmarks.rjac_returns_sample_count} rows)</strong>
              <p className="text-[#6c6057]">Source: rjac/e-commerce-customer-support-qa</p>
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(datasets.benchmarks.rjac_mapped_categories).map(([k, v]) => (
                  <span key={k} className="px-2 py-0.5 rounded bg-white border border-[#d7cbbd]">
                    {k}: {v}
                  </span>
                ))}
              </div>
            </div>
            <div className="rounded-xl bg-[#faf7f2] border border-[#e8dfd3] p-3.5 space-y-1.5">
              <strong className="block">HuggingFace Order/Refund Intents ({datasets.benchmarks.bitext_orders_sample_count} rows)</strong>
              <p className="text-[#6c6057]">Source: bitext/Bitext-customer-support-llm-chatbot-training-dataset</p>
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(datasets.benchmarks.bitext_intents).map(([k, v]) => (
                  <span key={k} className="px-2 py-0.5 rounded bg-white border border-[#d7cbbd]">
                    {k}: {v}
                  </span>
                ))}
              </div>
            </div>
          </div>
          <div className="space-y-1 text-xs text-[#6c6057]">
            {datasets.sources.map((src) => (
              <div key={src.id}>
                • <strong>{src.title}</strong> ({src.pillar}) — {src.use_in_vaada}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
