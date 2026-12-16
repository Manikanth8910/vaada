"use client";

import React, { useEffect, useState } from "react";
import { Calendar, CloudRain, CloudSun, Plus, Store, TrafficCone, Volume2 } from "lucide-react";
import { api } from "@/lib/api";
import { speakText } from "@/lib/speech";
import { useVaada } from "@/components/VaadaProvider";
import type { BazaarIntelligenceResponse } from "@/lib/types";

export default function BazaarBrainPage() {
  const { shopId, lang, t } = useVaada();
  const [data, setData] = useState<BazaarIntelligenceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);

  const todayStr = new Date().toISOString().slice(0, 10);
  const [title, setTitle] = useState("");
  const [eventType, setEventType] = useState("temple_festival");
  const [startDate, setStartDate] = useState(todayStr);
  const [endDate, setEndDate] = useState(todayStr);
  const [demandShift, setDemandShift] = useState(40);
  const [turnaroundDelta, setTurnaroundDelta] = useState(2);
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      setData(await api.bazaar(shopId));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [shopId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !note.trim()) return;
    setSaving(true);
    try {
      await api.addBazaarEvent({
        shop_id: shopId,
        title,
        event_type: eventType,
        start_date: startDate,
        end_date: endDate,
        demand_shift_pct: demandShift,
        turnaround_delta_days: turnaroundDelta,
        weather_or_traffic_note: note,
        outcome_observation: note,
      });
      setShowForm(false);
      setTitle("");
      setNote("");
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
            <CloudSun className="w-6 h-6 text-[#0f6e62]" />
            <span>{t.bazaarTitle}</span>
          </h2>
          <p className="text-sm text-[#6c6057] mt-1">
            Festivals, rain, weekday rush, and road closures in {data?.city || "your area"}.
          </p>
        </div>

        <div className="flex flex-wrap gap-2 shrink-0">
          {data && (
            <button
              type="button"
              onClick={() => {
                const msg = data.advisories.slice(0, 2).join(" ");
                speakText(msg || `Active events: ${data.active_events.length}`, lang);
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
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0f6e62] hover:bg-[#0c594f] text-white text-xs font-bold cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Add Local Event</span>
          </button>
        </div>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3 text-xs">
          <h3 className="font-bold text-sm">Record Neighbourhood Condition (Retained in Hindsight)</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Event title (e.g. Temple Fair / Heavy Rain)"
              required
              className="rounded-xl border border-[#d7cbbd] px-3 py-2"
            />
            <select
              value={eventType}
              onChange={(e) => setEventType(e.target.value)}
              className="rounded-xl border border-[#d7cbbd] px-3 py-2 bg-white"
            >
              <option value="temple_festival">Temple Festival</option>
              <option value="wedding_muhurtham">Wedding Muhurtham</option>
              <option value="heavy_rainfall">Heavy Rainfall</option>
              <option value="road_closure">Road Closure / Construction</option>
              <option value="school_holiday">School Holidays</option>
            </select>
            <div className="flex gap-2">
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="flex-1 rounded-xl border border-[#d7cbbd] px-2.5 py-2"
              />
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="flex-1 rounded-xl border border-[#d7cbbd] px-2.5 py-2"
              />
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <label className="flex items-center gap-2 bg-[#faf7f2] px-3 py-2 rounded-xl border border-[#e8dfd3]">
              <span>Demand Shift %:</span>
              <input
                type="number"
                value={demandShift}
                onChange={(e) => setDemandShift(Number(e.target.value) || 0)}
                className="w-16 bg-white border border-[#d7cbbd] rounded px-2 py-1"
              />
            </label>
            <label className="flex items-center gap-2 bg-[#faf7f2] px-3 py-2 rounded-xl border border-[#e8dfd3]">
              <span>Turnaround +Days:</span>
              <input
                type="number"
                value={turnaroundDelta}
                onChange={(e) => setTurnaroundDelta(Number(e.target.value) || 0)}
                className="w-16 bg-white border border-[#d7cbbd] rounded px-2 py-1"
              />
            </label>
            <input
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Observed impact on traffic, footfall, or vendor pickups..."
              required
              className="rounded-xl border border-[#d7cbbd] px-3 py-2"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="px-3.5 py-2 rounded-xl border border-[#d7cbbd] font-semibold cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-2 rounded-xl bg-[#0f6e62] text-white font-bold cursor-pointer"
            >
              {saving ? "Saving..." : "Save Local Context"}
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 text-sm text-[#6c6057]">
          Loading local market patterns...
        </div>
      ) : data ? (
        <>
          {/* Active Advisories */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5">
              <span className="text-xs text-[#6c6057] font-semibold">Active Local Events Today</span>
              <div className="text-3xl font-bold mt-1">{data.active_events.length}</div>
            </div>
            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5">
              <span className="text-xs text-[#6c6057] font-semibold">Net Demand Shift</span>
              <div className="text-3xl font-bold text-[#0f6e62] mt-1">
                {data.net_demand_shift_pct >= 0 ? `+${data.net_demand_shift_pct}%` : `${data.net_demand_shift_pct}%`}
              </div>
            </div>
            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5">
              <span className="text-xs text-[#6c6057] font-semibold">Recommended Logistics Buffer</span>
              <div className="text-3xl font-bold text-[#b85d19] mt-1">+{data.recommended_extra_days} day(s)</div>
            </div>
          </div>

          {data.advisories.length > 0 && (
            <div className="rounded-2xl bg-sky-50 border border-sky-200 p-4 space-y-1.5 text-xs text-sky-950">
              <div className="font-bold uppercase tracking-wider text-[11px]">Active Neighbourhood Advisories</div>
              {data.advisories.map((adv, idx) => (
                <p key={idx}>{adv}</p>
              ))}
            </div>
          )}

          {/* Weekday Traffic Pattern + Live Weather */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {data.weekday_pattern && (
              <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold">Customer Traffic by Weekday</h3>
                  <span className="text-xs font-semibold text-[#0f6e62]">
                    Peak: {data.weekday_pattern.peak_weekday} · Quiet: {data.weekday_pattern.quietest_weekday}
                  </span>
                </div>
                <div className="grid grid-cols-7 gap-2 items-end h-28 pt-3">
                  {data.weekday_pattern.series.map((d) => {
                    const maxVal = Math.max(1, ...data.weekday_pattern!.series.map((x) => x.orders));
                    const pct = Math.max(12, Math.round((d.orders / maxVal) * 100));
                    return (
                      <div key={d.day} className="flex flex-col items-center justify-end h-full gap-1">
                        <span className="text-[10px] font-bold">{d.orders}</span>
                        <div
                          className="w-full rounded-t-lg bg-[#0f6e62]/85"
                          style={{ height: `${pct}%` }}
                        />
                        <span className="text-[11px] font-semibold text-[#6c6057]">{d.day}</span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold">Live 5-Day Weather ({data.city})</h3>
                <span className="text-[11px] font-semibold text-[#6c6057]">
                  {data.live_weather?.online ? "Open-Meteo Live Feed" : "Weather feed offline"}
                </span>
              </div>
              {data.live_weather?.online && data.live_weather.days.length > 0 ? (
                <div className="grid grid-cols-5 gap-2 text-center text-xs">
                  {data.live_weather.days.map((day) => (
                    <div
                      key={day.date}
                      className={`rounded-xl p-2.5 border ${
                        day.precip_mm >= 10
                          ? "bg-sky-50 border-sky-300 text-sky-950"
                          : "bg-[#faf7f2] border-[#e8dfd3]"
                      }`}
                    >
                      <span className="block text-[10px] font-bold">{day.date.slice(5)}</span>
                      <span className="block text-sm font-bold mt-1">{day.max_temp_c}°C</span>
                      <span className="block text-[10px] text-[#6c6057]">{day.precip_mm} mm</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-[#6c6057]">
                  Live Open-Meteo weather unavailable in current network mode; local historical weather events remain active below.
                </p>
              )}
            </div>
          </div>

          {/* Local Market Anomalies */}
          {data.market_anomalies && data.market_anomalies.length > 0 && (
            <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-2.5">
              <h3 className="text-sm font-bold">Local Market Anomaly Detection</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs">
                {data.market_anomalies.map((anom) => (
                  <div key={anom.event_id} className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-amber-950">
                    <span className="text-[10px] font-bold uppercase tracking-wider block">
                      {anom.severity} anomaly
                    </span>
                    <span>{anom.summary}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Learned Neighbourhood Patterns */}
          <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
            <h3 className="text-base font-bold flex items-center gap-2">
              <Store className="w-4 h-4 text-[#0f6e62]" />
              <span>Learned Neighbourhood Behaviour Patterns</span>
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {data.learned_patterns.map((pat) => (
                <div key={pat.event_type} className="rounded-xl border border-[#e8dfd3] bg-[#faf7f2] p-4 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider flex items-center gap-1.5">
                      {pat.event_type === "heavy_rainfall" ? (
                        <CloudRain className="w-3.5 h-3.5 text-sky-700" />
                      ) : pat.event_type === "road_closure" ? (
                        <TrafficCone className="w-3.5 h-3.5 text-amber-700" />
                      ) : (
                        <Calendar className="w-3.5 h-3.5 text-[#b85d19]" />
                      )}
                      {pat.event_type.replace("_", " ")}
                    </span>
                    <span className="text-xs font-semibold text-[#0f6e62]">
                      Avg {pat.avg_demand_shift_pct >= 0 ? `+${pat.avg_demand_shift_pct}%` : `${pat.avg_demand_shift_pct}%`} demand · +{pat.turnaround_delta_days}d
                    </span>
                  </div>
                  <p className="text-xs text-[#3e352f]">{pat.insight}</p>
                </div>
              ))}
            </div>
          </div>

          {/* All Events Timeline */}
          <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 space-y-3">
            <h3 className="text-sm font-bold uppercase tracking-wider text-[#6c6057]">
              Event &amp; Weather History ({data.city})
            </h3>
            <div className="space-y-2.5">
              {[...data.active_events, ...data.upcoming_events, ...data.past_events].map((ev) => (
                <div key={ev.id} className="rounded-xl border border-[#efe6d8] bg-[#faf7f2] p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-sm">{ev.title}</span>
                      {ev.is_active && (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-emerald-100 text-emerald-900">
                          Active Now
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-[#6c6057]">
                      {ev.start_date} → {ev.end_date} · {ev.weather_or_traffic_note}
                    </p>
                    <p className="text-xs text-[#0b4f47] font-medium">{ev.outcome_observation}</p>
                  </div>
                  <div className="text-xs font-bold shrink-0 text-right">
                    <span className="block">{ev.demand_shift_pct >= 0 ? `+${ev.demand_shift_pct}%` : `${ev.demand_shift_pct}%`} demand</span>
                    <span className="text-[#b85d19]">+{ev.turnaround_delta_days}d turnaround</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
