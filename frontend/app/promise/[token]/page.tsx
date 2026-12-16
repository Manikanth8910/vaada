"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { CheckCircle2, Clock, Scissors, Volume2 } from "lucide-react";
import { api } from "@/lib/api";
import { speakText } from "@/lib/speech";
import type { PublicPromiseOut } from "@/lib/types";

const STAGES = ["received", "in_progress", "ready", "delivered"];

export default function PublicPromisePage() {
  const params = useParams<{ token: string }>();
  const [data, setData] = useState<PublicPromiseOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!params?.token) return;
    api
      .publicPromise(params.token)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Order link not found"));
  }, [params?.token]);

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6">
        <div className="bg-white rounded-2xl border border-[#e8dfd3] p-8 max-w-md w-full text-center">
          <h1 className="text-xl font-bold mb-2">Promise Link Unavailable</h1>
          <p className="text-sm text-[#6c6057]">{error}</p>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6 text-sm text-[#6c6057]">
        Loading your order status...
      </div>
    );
  }

  const normalizedStatus = data.status === "late" || data.status === "returned" ? "delivered" : data.status;
  const activeIdx = Math.max(0, STAGES.indexOf(normalizedStatus));

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-[#faf7f2]">
      <div className="bg-white rounded-3xl border border-[#e8dfd3] max-w-lg w-full p-6 sm:p-8 space-y-6 shadow-sm">
        <div className="flex items-center justify-between border-b border-[#efe6d8] pb-4">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-[#0f6e62] text-white flex items-center justify-center">
              <Scissors className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold">{data.shop_name}</h1>
              <p className="text-xs text-[#6c6057]">{data.shop_city} · Customer Promise Card</p>
            </div>
          </div>
          <span className="text-xs font-mono text-[#6c6057]">{data.order_id}</span>
        </div>

        <div className="space-y-1">
          <p className="text-sm text-[#6c6057]">Namaste {data.customer_first_name},</p>
          <h2 className="text-xl font-bold capitalize">
            {data.embellishment !== "none" ? `${data.embellishment} embroidery ` : ""}
            {data.fabric} {data.item_type}
          </h2>
          {data.modifications && (
            <p className="text-xs text-[#6c6057]">Custom notes: {data.modifications}</p>
          )}
        </div>

        <div className="rounded-2xl bg-[#eef6f5] border border-[#cce4e0] p-4 flex items-center justify-between gap-3">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-wider text-[#0f6e62] block">
              Promised Delivery Date
            </span>
            <span className="text-2xl font-bold text-[#0b4f47]">{data.promised_date}</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() =>
                speakText(
                  `Namaste ${data.customer_first_name}. Your ${data.fabric} ${data.item_type} from ${data.shop_name} is currently ${data.status.replace("_", " ")}. Delivery date is ${data.promised_date}.`,
                  "en"
                )
              }
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-white border border-[#cce4e0] text-xs font-bold text-[#0f6e62] cursor-pointer"
            >
              <Volume2 className="w-4 h-4" />
              <span>Listen</span>
            </button>
            <Clock className="w-6 h-6 text-[#0f6e62]" />
          </div>
        </div>

        {/* Progress Steps */}
        <div className="grid grid-cols-4 gap-2 pt-2">
          {STAGES.map((st, idx) => {
            const done = idx <= activeIdx;
            return (
              <div key={st} className="text-center space-y-1.5">
                <div
                  className={`mx-auto h-8 w-8 rounded-full flex items-center justify-center text-xs font-bold ${
                    done ? "bg-[#0f6e62] text-white" : "bg-[#f2ece4] text-[#6c6057]"
                  }`}
                >
                  {done ? <CheckCircle2 className="w-4 h-4" /> : idx + 1}
                </div>
                <span className="block text-[11px] font-semibold capitalize text-[#4a4039]">
                  {st.replace("_", " ")}
                </span>
              </div>
            );
          })}
        </div>

        <p className="text-[11px] text-center text-[#6c6057] pt-2 border-t border-[#efe6d8]">
          Read-only order tracking link powered by Vaada. Please contact {data.shop_name} for alterations or pickup changes.
        </p>
      </div>
    </div>
  );
}
