"use client";

import React, { useEffect, useState } from "react";
import { Clock3, Info, Play } from "lucide-react";
import { api } from "@/lib/api";
import { useVaada } from "@/components/VaadaProvider";
import type { SimCompareResponse } from "@/lib/types";

export default function TimeMachinePage() {
  const { shopId } = useVaada();
  const [seed, setSeed] = useState(42);
  const [numOrders, setNumOrders] = useState(40);
  const [weekCursor, setWeekCursor] = useState(4);
  const [data, setData] = useState<SimCompareResponse | null>(null);
  const [running, setRunning] = useState(false);

  const runSim = async (targetSeed = seed, count = numOrders) => {
    setRunning(true);
    try {
      const res = await api.runSim(shopId, targetSeed, count);
      setData(res);
    } finally {
      setRunning(false);
    }
  };

  useEffect(() => {
    api.compareSim(shopId, seed, numOrders).then(setData).catch(() => {});
  }, [shopId]);

  const off = data?.memory_off;
  const on = data?.memory_on;

  const offPoint = off?.timeline.find((w) => w.week === weekCursor);
  const onPoint = on?.timeline.find((w) => w.week === weekCursor);

  const offWeekRate = offPoint ? Math.round((offPoint.late_so_far / Math.max(1, offPoint.orders_so_far)) * 1000) / 10 : 0;
  const onWeekRate = onPoint ? Math.round((onPoint.late_so_far / Math.max(1, onPoint.orders_so_far)) * 1000) / 10 : 0;

  // SVG chart coordinates (width 640, height 220)
  const W = 640;
  const H = 220;
  const padL = 44;
  const padR = 24;
  const padT = 20;
  const padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const xForWeek = (w: number) => padL + ((w - 1) / 3) * plotW;
  const yForPct = (pct: number) => padT + plotH - (Math.min(100, Math.max(0, pct)) / 100) * plotH;

  const offPath = (off?.timeline || [])
    .map((pt, i) => `${i === 0 ? "M" : "L"} ${xForWeek(pt.week)} ${yForPct(pt.rolling_miss_rate_pct)}`)
    .join(" ");
  const onPath = (on?.timeline || [])
    .map((pt, i) => `${i === 0 ? "M" : "L"} ${xForWeek(pt.week)} ${yForPct(pt.rolling_miss_rate_pct)}`)
    .join(" ");

  const visibleTracesOn = (on?.sample_traces || []).filter((tr) => tr.week <= weekCursor);
  const visibleTracesOff = (off?.sample_traces || []).filter((tr) => tr.week <= weekCursor);

  return (
    <div className="space-y-6">
      {/* Header + Controls */}
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Clock3 className="w-6 h-6 text-[#0f6e62]" />
            <span>Memory Time Machine</span>
          </h2>
          <p className="text-sm text-[#6c6057] mt-1">
            Replays the exact same {numOrders}-order month twice with Memory OFF vs Memory ON.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <label className="text-xs font-semibold flex items-center gap-1.5 bg-[#faf7f2] px-3 py-2 rounded-xl border border-[#e8dfd3]">
            <span>Seed</span>
            <input
              type="number"
              value={seed}
              onChange={(e) => setSeed(Number(e.target.value) || 42)}
              className="w-16 bg-white rounded-md border border-[#d7cbbd] px-2 py-1 text-xs"
            />
          </label>
          <label className="text-xs font-semibold flex items-center gap-1.5 bg-[#faf7f2] px-3 py-2 rounded-xl border border-[#e8dfd3]">
            <span>Orders</span>
            <input
              type="number"
              min={16}
              max={80}
              value={numOrders}
              onChange={(e) => setNumOrders(Math.min(80, Math.max(16, Number(e.target.value) || 40)))}
              className="w-16 bg-white rounded-md border border-[#d7cbbd] px-2 py-1 text-xs"
            />
          </label>
          <button
            type="button"
            onClick={() => runSim(seed, numOrders)}
            disabled={running}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#0f6e62] hover:bg-[#0c594f] text-white text-xs font-bold cursor-pointer disabled:opacity-50"
          >
            <Play className="w-4 h-4" />
            <span>{running ? "Running Replay..." : "Run Replay"}</span>
          </button>
        </div>
      </div>

      {/* Honest Simulation Disclaimer */}
      <div className="rounded-2xl bg-amber-50 border border-amber-200 p-4 text-xs text-amber-950 flex items-start gap-2.5">
        <Info className="w-4 h-4 shrink-0 mt-0.5 text-[#b85d19]" />
        <div>
          <strong>Simulated Benchmark:</strong>{" "}
          {data?.simulation_disclaimer ||
            "Synthetic simulation with a fixed seed and hidden ground-truth delay model. The agent never reads the ground truth."}
        </div>
      </div>

      {/* Interaction 1 -> 5 -> 20 Learning Curve Progression */}
      {data?.learning_milestones && data.learning_milestones.length > 0 && (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-4">
          <div>
            <h3 className="text-sm font-bold uppercase tracking-wider text-[#0f6e62]">
              Watch It Learn: Interaction 1 → 5 → 20+
            </h3>
            <p className="text-xs text-[#6c6057] mt-0.5">
              Same hidden delay model — showing how Vaada progresses from generic cold-start replies to calibrated boutique expertise.
            </p>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {data.learning_milestones.map((m) => (
              <div key={m.interaction_number} className="rounded-2xl border border-[#e8dfd3] bg-[#faf7f2] p-4 space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-[#1f1a17]">{m.stage_title}</span>
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white border border-[#d7cbbd]">
                    {m.recalled_memories_count} mems · {m.active_rules_count} rules
                  </span>
                </div>
                <p className="text-xs text-[#4a4039] italic">&ldquo;{m.prompt_example}&rdquo;</p>
                <div className="rounded-xl bg-red-50 border border-red-200 p-2.5 text-[11px] text-red-950">
                  <strong>Memory OFF:</strong> {m.memory_off_reply}
                </div>
                <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-2.5 text-[11px] text-emerald-950">
                  <strong>Memory ON:</strong> {m.memory_on_reply}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Week Slider */}
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold uppercase tracking-wider text-[#6c6057]">
            Simulated Month Timeline Slider
          </span>
          <span className="text-sm font-bold text-[#0f6e62]">
            Showing through Week {weekCursor} ({onPoint?.orders_so_far || 0} of {numOrders} orders)
          </span>
        </div>
        <input
          type="range"
          min={1}
          max={4}
          step={1}
          value={weekCursor}
          onChange={(e) => setWeekCursor(Number(e.target.value))}
          className="w-full accent-[#0f6e62] cursor-pointer"
        />
        <div className="flex justify-between text-[11px] font-semibold text-[#6c6057]">
          <span>Week 1 (Cold Start)</span>
          <span>Week 2</span>
          <span>Week 3</span>
          <span>Week 4 (Learned)</span>
        </div>
      </div>

      {/* Side-by-side Metrics */}
      {off && on && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Memory OFF */}
          <div className="bg-white rounded-2xl border border-red-200 p-5 space-y-4">
            <div className="flex items-center justify-between">
              <span className="px-3 py-1 rounded-full text-xs font-bold bg-red-100 text-red-900">
                Memory OFF (Baseline)
              </span>
              <span className="text-xs text-[#6c6057]">Through Week {weekCursor}</span>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-xl bg-[#faf7f2] p-3">
                <span className="text-[11px] text-[#6c6057] block">Promise Miss Rate</span>
                <span className="text-2xl font-bold text-red-800">{offWeekRate}%</span>
                <span className="text-[11px] text-[#6c6057] block">Full month: {off.promise_miss_rate_pct}%</span>
              </div>
              <div className="rounded-xl bg-[#faf7f2] p-3">
                <span className="text-[11px] text-[#6c6057] block">Repeat Returns</span>
                <span className="text-2xl font-bold text-red-800">{offPoint?.returns_so_far ?? off.repeat_returns}</span>
                <span className="text-[11px] text-[#6c6057] block">Avg late: {off.avg_days_late}d</span>
              </div>
            </div>
            <p className="text-xs text-[#6c6057]">
              Estimated cost through Week {weekCursor}: <strong>₹{offPoint?.cumulative_cost_inr.toLocaleString("en-IN")}</strong>
            </p>
          </div>

          {/* Memory ON */}
          <div className="bg-white rounded-2xl border border-emerald-300 p-5 space-y-4">
            <div className="flex items-center justify-between">
              <span className="px-3 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-900">
                Memory ON (Vaada + Hindsight)
              </span>
              <span className="text-xs text-[#6c6057]">Through Week {weekCursor}</span>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-xl bg-[#eef6f5] p-3">
                <span className="text-[11px] text-[#0f6e62] block">Promise Miss Rate</span>
                <span className="text-2xl font-bold text-[#0b4f47]">{onWeekRate}%</span>
                <span className="text-[11px] text-[#0f6e62] block">Full month: {on.promise_miss_rate_pct}%</span>
              </div>
              <div className="rounded-xl bg-[#eef6f5] p-3">
                <span className="text-[11px] text-[#0f6e62] block">Repeat Returns</span>
                <span className="text-2xl font-bold text-[#0b4f47]">{onPoint?.returns_so_far ?? on.repeat_returns}</span>
                <span className="text-[11px] text-[#0f6e62] block">Avg late: {on.avg_days_late}d</span>
              </div>
            </div>
            <p className="text-xs text-[#0b4f47]">
              Estimated cost through Week {weekCursor}: <strong>₹{onPoint?.cumulative_cost_inr.toLocaleString("en-IN")}</strong>{" "}
              <span className="text-[#6c6057]">({on.cost_assumption_note})</span>
            </p>
          </div>
        </div>
      )}

      {/* Weekly Rolling Miss Rate Line Chart */}
      {off && on && (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-bold">Weekly Rolling Promise Miss Rate (%)</h3>
            <div className="flex items-center gap-4 text-xs font-semibold">
              <span className="inline-flex items-center gap-1.5 text-red-700">
                <span className="w-4 h-0.5 bg-red-600 inline-block" /> Memory OFF
              </span>
              <span className="inline-flex items-center gap-1.5 text-[#0f6e62]">
                <span className="w-4 h-0.5 bg-[#0f6e62] inline-block" /> Memory ON
              </span>
            </div>
          </div>

          <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-56 overflow-visible">
            {[0, 25, 50, 75, 100].map((tick) => {
              const y = yForPct(tick);
              return (
                <g key={tick}>
                  <line x1={padL} y1={y} x2={W - padR} y2={y} stroke="#efe6d8" strokeWidth="1" />
                  <text x={padL - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#6c6057">
                    {tick}%
                  </text>
                </g>
              );
            })}
            {[1, 2, 3, 4].map((w) => (
              <text key={w} x={xForWeek(w)} y={H - 8} textAnchor="middle" fontSize="11" fill="#6c6057">
                Week {w}
              </text>
            ))}

            {/* Highlight selected week */}
            <line
              x1={xForWeek(weekCursor)}
              y1={padT}
              x2={xForWeek(weekCursor)}
              y2={padT + plotH}
              stroke="#b85d19"
              strokeDasharray="4 4"
              strokeWidth="1.5"
            />

            {offPath && <path d={offPath} fill="none" stroke="#c0392b" strokeWidth="3" strokeDasharray="6 4" />}
            {onPath && <path d={onPath} fill="none" stroke="#0f6e62" strokeWidth="3.5" />}

            {off.timeline.map((pt) => (
              <g key={`off-${pt.week}`}>
                <circle cx={xForWeek(pt.week)} cy={yForPct(pt.rolling_miss_rate_pct)} r="5" fill="#c0392b" />
                <text x={xForWeek(pt.week)} y={yForPct(pt.rolling_miss_rate_pct) - 10} textAnchor="middle" fontSize="10" fill="#c0392b" fontWeight="bold">
                  {pt.rolling_miss_rate_pct}%
                </text>
              </g>
            ))}
            {on.timeline.map((pt) => (
              <g key={`on-${pt.week}`}>
                <circle cx={xForWeek(pt.week)} cy={yForPct(pt.rolling_miss_rate_pct)} r="5" fill="#0f6e62" />
                <text x={xForWeek(pt.week)} y={yForPct(pt.rolling_miss_rate_pct) + 16} textAnchor="middle" fontSize="10" fill="#0f6e62" fontWeight="bold">
                  {pt.rolling_miss_rate_pct}%
                </text>
              </g>
            ))}
          </svg>
        </div>
      )}

      {/* Side-by-side Order Trace Comparison */}
      {off && on && (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
          <h3 className="text-sm font-bold">Order-by-Order Replay (Recent orders through Week {weekCursor})</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-[#e8dfd3] text-[#6c6057]">
                  <th className="py-2 pr-3">#</th>
                  <th className="py-2 pr-3">Wk</th>
                  <th className="py-2 pr-3">Customer &amp; Item</th>
                  <th className="py-2 pr-3">Memory OFF Quote vs Actual</th>
                  <th className="py-2 pr-3">Memory ON Quote vs Actual</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#efe6d8]">
                {visibleTracesOn.slice(-10).map((onTr) => {
                  const offTr = visibleTracesOff.find((x) => x.seq === onTr.seq);
                  return (
                    <tr key={onTr.seq}>
                      <td className="py-2 pr-3 font-mono">{onTr.seq}</td>
                      <td className="py-2 pr-3">W{onTr.week}</td>
                      <td className="py-2 pr-3">
                        <strong>{onTr.customer_name}</strong> · {onTr.embellishment} {onTr.fabric} {onTr.item_type}
                      </td>
                      <td className="py-2 pr-3">
                        {offTr ? (
                          <span className={offTr.was_late ? "text-red-700 font-semibold" : "text-emerald-800"}>
                            Promised {offTr.promised_days}d / Actual {offTr.actual_days}d{" "}
                            {offTr.was_late ? "(LATE)" : "(OK)"}
                            {offTr.had_repeat_return ? " · RETURN" : ""}
                          </span>
                        ) : null}
                      </td>
                      <td className="py-2 pr-3">
                        <span className={onTr.was_late ? "text-red-700 font-semibold" : "text-[#0f6e62] font-semibold"}>
                          Promised {onTr.promised_days}d / Actual {onTr.actual_days}d{" "}
                          {onTr.was_late ? "(LATE)" : "(ON TIME)"}
                          {onTr.had_repeat_return ? " · RETURN" : ""}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
