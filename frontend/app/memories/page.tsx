"use client";

import React, { useEffect, useState } from "react";
import { Brain, Pencil, RefreshCw, Search, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { useVaada } from "@/components/VaadaProvider";
import type { CustomerSummary, MemoryItem } from "@/lib/types";

export default function MemoryInspectorPage() {
  const { shopId, currentShop } = useVaada();
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [customers, setCustomers] = useState<CustomerSummary[]>([]);
  const [q, setQ] = useState("");
  const [customerId, setCustomerId] = useState("");
  const [loading, setLoading] = useState(true);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editText, setEditText] = useState("");
  const [syncMsg, setSyncMsg] = useState<string | null>(null);

  const load = async (search = q, cust = customerId) => {
    setLoading(true);
    try {
      const [mems, custs] = await Promise.all([
        api.memories(shopId, search || undefined, cust || undefined),
        api.customers(shopId),
      ]);
      setMemories(mems);
      setCustomers(custs);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setQ("");
    setCustomerId("");
    load("", "");
  }, [shopId]);

  const handleSaveEdit = async (id: string) => {
    if (!editText.trim()) return;
    await api.patchMemory(id, editText.trim());
    setEditingId(null);
    await load();
  };

  const handleDelete = async (id: string) => {
    await api.deleteMemory(id);
    await load();
  };

  const handleSync = async () => {
    setSyncMsg(null);
    const res = await api.syncMemories(shopId);
    setSyncMsg(`Synced ${res.synced} pending memory item(s) to Hindsight bank ${currentShop?.hindsight_bank_id || ""}.`);
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Brain className="w-6 h-6 text-[#0f6e62]" />
            <span>Memory Inspector</span>
          </h2>
          <p className="text-sm text-[#6c6057] mt-1">
            Inspect, edit, or delete memories in bank{" "}
            <code className="font-mono text-xs bg-[#faf7f2] px-1.5 py-0.5 rounded border border-[#e8dfd3]">
              {currentShop?.hindsight_bank_id || "shop_lakshmi_boutique"}
            </code>
            . Deleting removes both Hindsight and DB references.
          </p>
        </div>

        <button
          type="button"
          onClick={handleSync}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-[#d7cbbd] bg-[#faf7f2] hover:bg-[#efe6d8] text-xs font-bold cursor-pointer shrink-0"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Sync to Hindsight</span>
        </button>
      </div>

      {syncMsg && (
        <div className="rounded-xl bg-[#eef6f5] border border-[#cce4e0] px-4 py-2.5 text-xs text-[#0b4f47] font-medium">
          {syncMsg}
        </div>
      )}

      {/* Search & Customer Filter */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          load();
        }}
        className="bg-white rounded-2xl border border-[#e8dfd3] p-4 flex flex-col sm:flex-row gap-3"
      >
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-[#6c6057] absolute left-3 top-3" />
          <input
            type="text"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search memories by topic, cause, or customer..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-[#d7cbbd] bg-[#faf7f2] text-sm"
          />
        </div>
        <select
          value={customerId}
          onChange={(e) => {
            setCustomerId(e.target.value);
            load(q, e.target.value);
          }}
          className="rounded-xl border border-[#d7cbbd] bg-[#faf7f2] px-3 py-2 text-sm"
        >
          <option value="">All Customers</option>
          {customers.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-[#1f1a17] text-white text-xs font-bold cursor-pointer"
        >
          Filter
        </button>
      </form>

      {/* Memory List */}
      <div className="space-y-3">
        {loading ? (
          <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 text-sm text-[#6c6057]">
            Loading memories...
          </div>
        ) : memories.length === 0 ? (
          <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 text-sm text-[#6c6057] text-center">
            No matching memories in this shop bank.
          </div>
        ) : (
          memories.map((mem) => (
            <div key={mem.id} className="bg-white rounded-2xl border border-[#e8dfd3] p-4 space-y-2.5 shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2 text-[11px]">
                  <span className="px-2.5 py-0.5 rounded-full font-bold uppercase bg-[#eef6f5] text-[#0b4f47]">
                    {mem.category}
                  </span>
                  {mem.customer_name && (
                    <span className="px-2.5 py-0.5 rounded-full font-semibold bg-[#faf7f2] border border-[#e8dfd3]">
                      {mem.customer_name}
                    </span>
                  )}
                  <span className="text-[#6c6057]">
                    Source: {mem.source} · {mem.created_at.slice(0, 10)}
                  </span>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => {
                      setEditingId(mem.id);
                      setEditText(mem.text);
                    }}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[#e8dfd3] text-xs font-semibold hover:bg-[#faf7f2] cursor-pointer"
                  >
                    <Pencil className="w-3 h-3" /> Edit
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(mem.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-red-200 text-red-800 bg-red-50 hover:bg-red-100 text-xs font-semibold cursor-pointer"
                  >
                    <Trash2 className="w-3 h-3" /> Delete
                  </button>
                </div>
              </div>

              {editingId === mem.id ? (
                <div className="space-y-2">
                  <textarea
                    rows={2}
                    value={editText}
                    onChange={(e) => setEditText(e.target.value)}
                    className="w-full rounded-xl border border-[#0f6e62] px-3 py-2 text-sm"
                  />
                  <div className="flex gap-2 justify-end">
                    <button
                      type="button"
                      onClick={() => setEditingId(null)}
                      className="px-3 py-1.5 rounded-lg border border-[#d7cbbd] text-xs font-semibold cursor-pointer"
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      onClick={() => handleSaveEdit(mem.id)}
                      className="px-3.5 py-1.5 rounded-lg bg-[#0f6e62] text-white text-xs font-bold cursor-pointer"
                    >
                      Save Memory
                    </button>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-[#1f1a17]">{mem.text}</p>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
