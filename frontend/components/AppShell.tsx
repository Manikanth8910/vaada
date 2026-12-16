"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Brain,
  ClipboardList,
  Clock3,
  CloudSun,
  Database,
  Eye,
  Layers,
  Mic,
  RotateCcw,
  Scale,
  ShieldCheck,
  Sparkles,
  Sun,
  Users,
  Wifi,
  WifiOff,
} from "lucide-react";
import { useVaada } from "./VaadaProvider";
import type { Lang } from "@/lib/types";

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { shopId, setShopId, shops, currentShop, lang, setLang, simpleMode, setSimpleMode, t, health } = useVaada();

  // Public customer promise page renders without owner workspace chrome
  if (pathname?.startsWith("/promise/")) {
    return <div className="min-h-screen bg-[#faf7f2]">{children}</div>;
  }

  const allNavItems = [
    { href: "/", label: t.navChat, icon: Mic, ownerCore: true },
    { href: "/dashboard", label: t.navDashboard, icon: ClipboardList, ownerCore: true },
    { href: "/briefing", label: t.navBriefing, icon: Sun, ownerCore: true },
    { href: "/returns", label: t.navReturns, icon: RotateCcw, ownerCore: true },
    { href: "/bazaar", label: t.navBazaar, icon: CloudSun, ownerCore: true },
    { href: "/shield", label: t.navShield, icon: ShieldCheck, ownerCore: true },
    { href: "/rules", label: t.navRules, icon: Scale, ownerCore: true },
    { href: "/customers", label: t.navCustomers, icon: Users, ownerCore: false },
    { href: "/time-machine", label: t.navTimeMachine, icon: Clock3, ownerCore: false },
    { href: "/memories", label: t.navMemories, icon: Brain, ownerCore: false },
    { href: "/hindsight", label: t.navHindsight, icon: Layers, ownerCore: false },
  ];

  // If user is already on a technical page, show all nav items so they never feel lost
  const onTechRoute = ["/customers", "/time-machine", "/memories", "/hindsight"].some((p) =>
    pathname?.startsWith(p)
  );
  const navItems = simpleMode && !onTechRoute ? allNavItems.filter((i) => i.ownerCore) : allNavItems;
  const memoryOnline = Boolean(health?.hindsight?.online);

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-[#faf7f2] text-[#1f1a17]">
      {/* Sidebar */}
      <aside className="w-full md:w-72 shrink-0 border-b md:border-b-0 md:border-r border-[#e8dfd3] bg-white px-5 py-5 flex flex-col gap-4">
        <div className="flex items-center justify-between md:block">
          <div className="flex items-center gap-2.5">
            <div className="h-11 w-11 rounded-2xl bg-[#0f6e62] text-white flex items-center justify-center font-bold text-xl shadow-sm">
              व
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">Vaada</h1>
              <p className="text-xs text-[#6c6057] font-medium">{t.brandSub}</p>
            </div>
          </div>

          {/* Language Switcher (large tap targets) */}
          <div className="flex items-center gap-1 md:mt-4 bg-[#faf7f2] p-1 rounded-xl border border-[#e8dfd3]">
            {(
              [
                ["en", "EN"],
                ["hi", "हिंदी"],
                ["te", "తెలుగు"],
              ] as [Lang, string][]
            ).map(([code, label]) => (
              <button
                key={code}
                type="button"
                onClick={() => setLang(code)}
                className={`flex-1 px-2.5 py-2 rounded-lg text-xs font-bold transition cursor-pointer ${
                  lang === code
                    ? "bg-[#1f1a17] text-white shadow-sm"
                    : "text-[#6c6057] hover:text-[#1f1a17]"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* Simple Owner View vs Full Technical View Switch */}
        <button
          type="button"
          onClick={() => setSimpleMode(!simpleMode)}
          className={`w-full flex items-center justify-between gap-2 rounded-xl px-3.5 py-2.5 text-xs font-bold border transition cursor-pointer ${
            simpleMode
              ? "bg-[#eef6f5] border-[#0f6e62]/40 text-[#0b4f47]"
              : "bg-[#faf7f2] border-[#d7cbbd] text-[#1f1a17]"
          }`}
        >
          <span className="flex items-center gap-2">
            {simpleMode ? <Sparkles className="w-4 h-4 text-[#0f6e62]" /> : <Eye className="w-4 h-4" />}
            <span>{simpleMode ? t.ownerMode : t.judgeMode}</span>
          </span>
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-white border border-[#d7cbbd]">
            {simpleMode ? "Switch to Full" : "Simple Mode"}
          </span>
        </button>

        {/* Shop Switcher */}
        <div className="rounded-xl border border-[#e8dfd3] bg-[#faf7f2] p-3">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#6c6057] mb-1.5">
            {simpleMode ? "Your Shop" : "Active Shop & Memory Bank"}
          </label>
          <select
            value={shopId}
            onChange={(e) => setShopId(e.target.value)}
            className="w-full rounded-lg border border-[#d7cbbd] bg-white px-2.5 py-2.5 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-[#0f6e62]"
          >
            {shops.length === 0 ? (
              <option value="lakshmi_boutique">Lakshmi Boutique (Guntur)</option>
            ) : (
              shops.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.city})
                </option>
              ))
            )}
          </select>
          {!simpleMode && (
            <div className="mt-2 flex items-center gap-1.5 text-[11px] text-[#6c6057]">
              <Database className="w-3.5 h-3.5 text-[#0f6e62]" />
              <span className="font-mono truncate">
                {currentShop?.hindsight_bank_id || "shop_lakshmi_boutique"}
              </span>
            </div>
          )}
        </div>

        {/* Navigation (bigger touch targets in Simple Mode) */}
        <nav className="flex md:flex-col gap-1.5 overflow-x-auto pb-1 md:pb-0">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/" ? pathname === "/" : pathname?.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-4 py-3 rounded-2xl text-sm font-bold whitespace-nowrap transition ${
                  active
                    ? "bg-[#0f6e62] text-white shadow-sm"
                    : "text-[#3a322c] hover:bg-[#faf7f2] border border-transparent hover:border-[#e8dfd3]"
                }`}
              >
                <Icon className="w-5 h-5 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* System Status Pill (only clutter-free in Simple Mode) */}
        {!simpleMode && (
          <div className="mt-auto pt-3 border-t border-[#e8dfd3] hidden md:flex flex-col gap-2">
            <div
              className={`flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium border ${
                memoryOnline
                  ? "bg-emerald-50 text-emerald-900 border-emerald-200"
                  : "bg-amber-50 text-amber-900 border-amber-200"
              }`}
            >
              {memoryOnline ? (
                <Wifi className="w-3.5 h-3.5 shrink-0" />
              ) : (
                <WifiOff className="w-3.5 h-3.5 shrink-0" />
              )}
              <span>
                {memoryOnline ? "Hindsight Memory Online" : "Memory Offline (Stats-only fallback)"}
              </span>
            </div>
            <p className="text-[11px] text-[#6c6057] leading-relaxed">
              Synthetic demo data only. Every promise verdict cites exact order counts and recalled memories.
            </p>
          </div>
        )}
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0 p-4 md:p-8 max-w-6xl w-full mx-auto">
        {children}
      </main>
    </div>
  );
}
