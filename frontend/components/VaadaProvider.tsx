"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { LABELS } from "@/lib/i18n";
import type { HealthResponse, Lang, Shop } from "@/lib/types";

interface VaadaContextValue {
  shopId: string;
  setShopId: (id: string) => void;
  shops: Shop[];
  currentShop: Shop | null;
  lang: Lang;
  setLang: (l: Lang) => void;
  simpleMode: boolean;
  setSimpleMode: (val: boolean) => void;
  t: Record<string, string>;
  health: HealthResponse | null;
  refreshHealth: () => Promise<void>;
}

const VaadaContext = createContext<VaadaContextValue | null>(null);

export function VaadaProvider({ children }: { children: React.ReactNode }) {
  const [shopId, setShopId] = useState("lakshmi_boutique");
  const [shops, setShops] = useState<Shop[]>([]);
  const [lang, setLang] = useState<Lang>("en");
  const [simpleMode, setSimpleModeState] = useState(true);
  const [health, setHealth] = useState<HealthResponse | null>(null);

  const setSimpleMode = (val: boolean) => {
    setSimpleModeState(val);
    try {
      window.localStorage.setItem("vaada_simple_mode", val ? "1" : "0");
    } catch {
      // ignore storage errors
    }
  };

  const refreshHealth = async () => {
    try {
      const h = await api.health();
      setHealth(h);
    } catch {
      setHealth(null);
    }
  };

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("vaada_simple_mode");
      if (saved === "0") setSimpleModeState(false);
    } catch {
      // ignore
    }
    api.shops().then(setShops).catch(() => {});
    refreshHealth();
  }, []);

  const currentShop = shops.find((s) => s.id === shopId) || shops[0] || null;

  return (
    <VaadaContext.Provider
      value={{
        shopId,
        setShopId,
        shops,
        currentShop,
        lang,
        setLang,
        simpleMode,
        setSimpleMode,
        t: LABELS[lang],
        health,
        refreshHealth,
      }}
    >
      {children}
    </VaadaContext.Provider>
  );
}

export function useVaada() {
  const ctx = useContext(VaadaContext);
  if (!ctx) throw new Error("useVaada must be used inside VaadaProvider");
  return ctx;
}
