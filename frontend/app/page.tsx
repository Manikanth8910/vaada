"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  ExternalLink,
  Mic,
  MicOff,
  Send,
  ShieldAlert,
  Sparkles,
  Volume2,
} from "lucide-react";
import { api } from "@/lib/api";
import { buildSpokenVerdict, speakText } from "@/lib/speech";
import { useVaada } from "@/components/VaadaProvider";
import type { ChatResponse, CustomerSummary, OrderItem, SampleMessage, StaffMember } from "@/lib/types";

interface ChatTurn {
  id: string;
  role: "owner" | "vaada" | "naive_off";
  text: string;
  response?: ChatResponse;
  createdOrder?: OrderItem;
}

interface BrowserSpeechRecognition {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((ev: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

const VISUAL_ITEMS = [
  { key: "heavy silk blouse", label: "Blouse", emoji: "👚", fabric: "silk" },
  { key: "silk kurta", label: "Kurta", emoji: "👘", fabric: "silk" },
  { key: "silk lehenga", label: "Lehenga", emoji: "👗", fabric: "silk" },
  { key: "cotton salwar set", label: "Salwar", emoji: "🧣", fabric: "cotton" },
  { key: "cotton alteration", label: "Alter", emoji: "✂️", fabric: "cotton" },
  { key: "teak dining table", label: "Table", emoji: "🪑", fabric: "teak" },
];

const VISUAL_WORK = [
  { key: "", label: "Plain", emoji: "⬜" },
  { key: "light embroidery", label: "Light Work", emoji: "✨" },
  { key: "heavy-embroidery", label: "Heavy Work", emoji: "👑" },
];

const VISUAL_DAYS = [
  { key: "tomorrow", label: "Tomorrow" },
  { key: "in 2 days", label: "2 Days" },
  { key: "by Friday", label: "This Friday" },
  { key: "next Friday", label: "Next Week" },
];

export default function ChatIntakePage() {
  const { shopId, currentShop, lang, simpleMode, t } = useVaada();
  const [samples, setSamples] = useState<SampleMessage[]>([]);
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [customers, setCustomers] = useState<CustomerSummary[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [simulateMemoryOff, setSimulateMemoryOff] = useState(false);

  // Zero-typing visual builder state
  const [tapCustomer, setTapCustomer] = useState("Meena Devi");
  const [tapItem, setTapItem] = useState(VISUAL_ITEMS[0].key);
  const [tapWork, setTapWork] = useState(VISUAL_WORK[2].key);
  const [tapWhen, setTapWhen] = useState(VISUAL_DAYS[2].key);

  // Voice state
  const [voiceLang, setVoiceLang] = useState<"en" | "hi" | "te">("hi");
  const [recording, setRecording] = useState(false);
  const [pendingVoiceTranscript, setPendingVoiceTranscript] = useState<string | null>(null);
  const [voiceStatus, setVoiceStatus] = useState<string | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const speechRecRef = useRef<BrowserSpeechRecognition | null>(null);

  // Date override & tailor per suggestion card
  const [customDates, setCustomDates] = useState<Record<string, string>>({});
  const [selectedStaff, setSelectedStaff] = useState<Record<string, string>>({});
  const [savingOrderFor, setSavingOrderFor] = useState<string | null>(null);

  useEffect(() => {
    setVoiceLang(lang);
  }, [lang]);

  useEffect(() => {
    api.samples().then(setSamples).catch(() => {});
  }, []);

  useEffect(() => {
    api.staff(shopId).then(setStaff).catch(() => {});
    api
      .customers(shopId)
      .then((list) => {
        setCustomers(list);
        if (list.length > 0) setTapCustomer(list[0].name);
      })
      .catch(() => {});
  }, [shopId]);

  const sendMessage = async (msgText: string) => {
    const trimmed = msgText.trim();
    if (!trimmed || loading) return;
    setError(null);
    setPendingVoiceTranscript(null);
    const ownerTurnId = `turn_${Date.now()}`;
    setTurns((prev) => [...prev, { id: ownerTurnId, role: "owner", text: trimmed }]);
    setInput("");
    setLoading(true);

    try {
      const res = await api.chat(shopId, trimmed);
      if (simulateMemoryOff) {
        const reqDate = res.extracted.resolved_date || "Friday";
        setTurns((prev) => [
          ...prev,
          {
            id: `off_${Date.now()}`,
            role: "naive_off",
            text: `Memory OFF preview: "Sure! Noted ${res.extracted.customer_name || "customer"}'s ${res.extracted.item_type || "order"} for ${reqDate}." (No calibration, no past delays, no customer fit check.)`,
            response: res,
          },
        ]);
      } else {
        setTurns((prev) => [
          ...prev,
          {
            id: `vaada_${Date.now()}`,
            role: "vaada",
            text: res.explanation,
            response: res,
          },
        ]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to analyze message");
    } finally {
      setLoading(false);
    }
  };

  const runVisualTapCheck = () => {
    const workPart = tapWork ? `${tapWork} ` : "";
    const constructed = `${tapCustomer} wants a ${workPart}${tapItem} ${tapWhen}.`;
    sendMessage(constructed);
  };

  const handleConfirmOrder = async (turnId: string, res: ChatResponse, chosenDate: string, choiceLabel: string) => {
    if (!res.extracted.customer_name || !res.extracted.item_type) return;
    setSavingOrderFor(turnId);
    setError(null);
    try {
      const created = await api.createOrder({
        shop_id: shopId,
        customer_name: res.extracted.customer_name,
        item_type: res.extracted.item_type,
        fabric: res.extracted.fabric,
        embellishment: res.extracted.embellishment,
        occasion: res.extracted.occasion,
        modifications: res.extracted.modifications,
        measurements_json: res.extracted.measurements_mentioned,
        price: res.extracted.price,
        promised_date: chosenDate,
        assigned_staff_id: selectedStaff[turnId] || null,
        idempotency_key: `ui_${turnId}`,
        suggestion_id: res.suggestion_id,
        owner_choice: choiceLabel,
      });
      setTurns((prev) =>
        prev.map((item) => (item.id === turnId ? { ...item, createdOrder: created } : item))
      );
      speakText(
        lang === "hi"
          ? `${created.customer_name} का ऑर्डर ${created.promised_date} के लिए सेव हो गया।`
          : lang === "te"
          ? `${created.customer_name} ఆర్డర్ ${created.promised_date} తేదీకి సేవ్ చేయబడింది.`
          : `Saved order for ${created.customer_name} for ${created.promised_date}.`,
        lang
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save order");
    } finally {
      setSavingOrderFor(null);
    }
  };

  const startVoiceCapture = async () => {
    setError(null);
    setVoiceStatus(null);

    const win = window as unknown as {
      SpeechRecognition?: new () => BrowserSpeechRecognition;
      webkitSpeechRecognition?: new () => BrowserSpeechRecognition;
    };
    const SpeechRec = win.SpeechRecognition || win.webkitSpeechRecognition;

    if (SpeechRec) {
      try {
        const rec = new SpeechRec();
        rec.lang = voiceLang === "hi" ? "hi-IN" : voiceLang === "te" ? "te-IN" : "en-IN";
        rec.interimResults = false;
        rec.maxAlternatives = 1;
        setRecording(true);
        setVoiceStatus(`Listening in ${rec.lang}...`);
        rec.onresult = (ev) => {
          const transcript = ev.results?.[0]?.[0]?.transcript || "";
          if (transcript) {
            setPendingVoiceTranscript(transcript);
            setInput(transcript);
            setVoiceStatus("Captured voice! Tap 'Yes, Check Promise' below.");
            speakText(transcript, voiceLang);
          }
          setRecording(false);
        };
        rec.onerror = () => {
          setRecording(false);
          startAudioRecorder();
        };
        rec.onend = () => setRecording(false);
        speechRecRef.current = rec;
        rec.start();
        return;
      } catch {
        setRecording(false);
      }
    }
    await startAudioRecorder();
  };

  const startAudioRecorder = async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Microphone recording is not supported in this browser.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks: BlobPart[] = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((tr) => tr.stop());
        const blob = new Blob(chunks, { type: "audio/webm" });
        setVoiceStatus("Listening to your voice via Whisper...");
        try {
          const tr = await api.transcribeVoice(blob, voiceLang);
          setPendingVoiceTranscript(tr.transcript);
          setInput(tr.transcript);
          setVoiceStatus("Heard you! Tap Yes to check promise.");
          speakText(tr.transcript, voiceLang);
        } catch (err) {
          setError(err instanceof Error ? err.message : "Voice transcription failed");
          setVoiceStatus(null);
        }
      };
      mediaRecorderRef.current = recorder;
      setRecording(true);
      setVoiceStatus("Recording... Tap Stop when finished.");
      recorder.start();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Microphone permission denied");
      setRecording(false);
    }
  };

  const stopVoiceCapture = () => {
    setRecording(false);
    speechRecRef.current?.stop();
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    }
  };

  return (
    <div className="space-y-5">
      {/* Voice-First Hero Bar */}
      <div className="bg-white rounded-3xl border border-[#e8dfd3] p-5 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">
            {currentShop?.name || "Lakshmi Boutique"} — {t.navChat}
          </h2>
          <p className="text-sm text-[#6c6057] mt-1">
            Speak in Hindi, Telugu, or English — or just tap 4 pictures below. No typing required.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 shrink-0">
          <button
            type="button"
            onClick={recording ? stopVoiceCapture : startVoiceCapture}
            className={`inline-flex items-center gap-2.5 px-6 py-4 rounded-2xl text-sm font-bold shadow-sm transition cursor-pointer ${
              recording
                ? "bg-red-600 text-white animate-pulse"
                : "bg-[#b85d19] hover:bg-[#9c4d12] text-white"
            }`}
          >
            {recording ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
            <span>{recording ? "Stop" : t.speakPrompt}</span>
          </button>

          {!simpleMode && (
            <label className="inline-flex items-center gap-2 px-3.5 py-2.5 rounded-xl border border-[#e8dfd3] bg-[#faf7f2] text-xs font-semibold cursor-pointer">
              <input
                type="checkbox"
                checked={simulateMemoryOff}
                onChange={(e) => setSimulateMemoryOff(e.target.checked)}
                className="accent-[#b85d19] w-4 h-4"
              />
              <span>Demo: Memory OFF</span>
            </label>
          )}
        </div>
      </div>

      {/* Zero-Typing 4-Tap Visual Order Builder */}
      <div className="bg-white rounded-3xl border border-[#e8dfd3] p-5 space-y-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm font-bold text-[#0f6e62]">{t.tapBuilderTitle}</p>
          <button
            type="button"
            onClick={() => speakText(t.tapBuilderTitle, lang)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#eef6f5] text-[#0f6e62] text-xs font-bold cursor-pointer"
          >
            <Volume2 className="w-3.5 h-3.5" /> {t.hearAdvice}
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
          {/* Step 1: Customer */}
          <div className="rounded-2xl bg-[#faf7f2] border border-[#e8dfd3] p-3 space-y-2">
            <span className="text-xs font-bold text-[#6c6057] block">{t.pickCustomer}</span>
            <div className="flex flex-wrap gap-1.5">
              {(customers.length > 0 ? customers.slice(0, 5).map((c) => c.name) : ["Meena Devi", "Kavitha Rao", "Priya Sharma", "Anitha Nair"]).map((cname) => (
                <button
                  key={cname}
                  type="button"
                  onClick={() => setTapCustomer(cname)}
                  className={`px-2.5 py-1.5 rounded-xl text-xs font-bold border cursor-pointer transition ${
                    tapCustomer === cname
                      ? "bg-[#1f1a17] text-white border-[#1f1a17]"
                      : "bg-white text-[#1f1a17] border-[#d7cbbd]"
                  }`}
                >
                  👤 {cname.split(" ")[0]}
                </button>
              ))}
            </div>
          </div>

          {/* Step 2: Item Emoji Tiles */}
          <div className="rounded-2xl bg-[#faf7f2] border border-[#e8dfd3] p-3 space-y-2">
            <span className="text-xs font-bold text-[#6c6057] block">{t.pickItem}</span>
            <div className="grid grid-cols-3 gap-1.5">
              {VISUAL_ITEMS.map((it) => (
                <button
                  key={it.key}
                  type="button"
                  onClick={() => setTapItem(it.key)}
                  className={`py-2 px-1 rounded-xl text-xs font-bold border flex flex-col items-center gap-0.5 cursor-pointer transition ${
                    tapItem === it.key
                      ? "bg-[#0f6e62] text-white border-[#0f6e62]"
                      : "bg-white text-[#1f1a17] border-[#d7cbbd]"
                  }`}
                >
                  <span className="text-lg">{it.emoji}</span>
                  <span>{it.label}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Step 3: Work Type */}
          <div className="rounded-2xl bg-[#faf7f2] border border-[#e8dfd3] p-3 space-y-2">
            <span className="text-xs font-bold text-[#6c6057] block">{t.pickWork}</span>
            <div className="flex flex-col gap-1.5">
              {VISUAL_WORK.map((wk) => (
                <button
                  key={wk.label}
                  type="button"
                  onClick={() => setTapWork(wk.key)}
                  className={`px-3 py-2 rounded-xl text-xs font-bold border text-left flex items-center gap-2 cursor-pointer transition ${
                    tapWork === wk.key
                      ? "bg-[#b85d19] text-white border-[#b85d19]"
                      : "bg-white text-[#1f1a17] border-[#d7cbbd]"
                  }`}
                >
                  <span>{wk.emoji}</span>
                  <span>{wk.label}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Step 4: Requested Date + Big Check Button */}
          <div className="rounded-2xl bg-[#faf7f2] border border-[#e8dfd3] p-3 flex flex-col justify-between gap-2">
            <div className="space-y-2">
              <span className="text-xs font-bold text-[#6c6057] block">{t.pickWhen}</span>
              <div className="grid grid-cols-2 gap-1.5">
                {VISUAL_DAYS.map((dy) => (
                  <button
                    key={dy.key}
                    type="button"
                    onClick={() => setTapWhen(dy.key)}
                    className={`py-2 px-2 rounded-xl text-xs font-bold border cursor-pointer transition ${
                      tapWhen === dy.key
                        ? "bg-[#1f1a17] text-white border-[#1f1a17]"
                        : "bg-white text-[#1f1a17] border-[#d7cbbd]"
                    }`}
                  >
                    {dy.label}
                  </button>
                ))}
              </div>
            </div>
            <button
              type="button"
              onClick={runVisualTapCheck}
              disabled={loading}
              className="w-full py-3 rounded-xl bg-[#0f6e62] hover:bg-[#0c594f] text-white text-sm font-bold shadow-xs cursor-pointer disabled:opacity-50"
            >
              {t.checkNow} →
            </button>
          </div>
        </div>
      </div>

      {/* Quick Sample Chips (visible in Full View or quick test) */}
      <div className="bg-white rounded-2xl border border-[#e8dfd3] p-4">
        <p className="text-xs font-semibold uppercase tracking-wider text-[#6c6057] mb-2">
          Quick Sample Messages (EN / Hinglish / Tenglish)
        </p>
        <div className="flex flex-wrap gap-2">
          {samples.map((s) => (
            <button
              key={s.label}
              type="button"
              onClick={() => sendMessage(s.message)}
              disabled={loading}
              className="px-3 py-1.5 rounded-full text-xs font-semibold bg-[#faf7f2] hover:bg-[#efe6d8] border border-[#dfd4c5] text-[#2e2722] transition cursor-pointer disabled:opacity-50"
            >
              {s.label}
            </button>
          ))}
        </div>
      </div>

      {/* Chat & Verdict Thread */}
      <div className="bg-[#f3ece2] rounded-3xl border border-[#e8dfd3] p-4 md:p-6 min-h-[260px] space-y-5">
        {turns.length === 0 ? (
          <div className="text-center py-8 text-[#6c6057] space-y-2">
            <Sparkles className="w-8 h-8 mx-auto text-[#0f6e62]" />
            <p className="font-bold text-base text-[#1f1a17]">
              Tap Speak, tap the 4 picture boxes above, or tap any sample message.
            </p>
          </div>
        ) : (
          turns.map((turn) => {
            if (turn.role === "owner") {
              return (
                <div key={turn.id} className="flex justify-end">
                  <div className="max-w-xl rounded-2xl rounded-tr-sm bg-[#0f6e62] text-white px-4 py-3 text-sm font-medium shadow-xs">
                    {turn.text}
                  </div>
                </div>
              );
            }

            if (turn.role === "naive_off") {
              return (
                <div key={turn.id} className="flex justify-start">
                  <div className="max-w-2xl rounded-2xl rounded-tl-sm bg-amber-50 border border-amber-300 px-5 py-4 space-y-2 shadow-xs">
                    <span className="inline-block text-[11px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-amber-200 text-amber-950">
                      Memory OFF Simulation
                    </span>
                    <p className="text-sm text-amber-950 font-medium">{turn.text}</p>
                  </div>
                </div>
              );
            }

            const res = turn.response;
            const cal = res?.calibration;
            const ext = res?.extracted;
            const riskBanner =
              cal?.risk === "high"
                ? { bg: "bg-red-600 text-white", label: t.riskHighTitle, Icon: ShieldAlert }
                : cal?.risk === "medium"
                ? { bg: "bg-amber-500 text-white", label: t.riskMediumTitle, Icon: AlertTriangle }
                : { bg: "bg-emerald-600 text-white", label: t.riskLowTitle, Icon: CheckCircle2 };

            const spokenText = cal && ext
              ? buildSpokenVerdict({
                  lang,
                  risk: cal.risk,
                  customerName: ext.customer_name || "Customer",
                  itemType: ext.item_type || "order",
                  safeDate: cal.suggested_safe_date,
                  requestedDate: cal.requested_date,
                  memoryTip: res?.recalled_memories?.[0]?.text,
                })
              : turn.text;

            return (
              <div key={turn.id} className="flex justify-start">
                <div className="max-w-3xl w-full rounded-3xl bg-white border-2 border-[#e2d7c8] overflow-hidden shadow-sm">
                  {/* Giant Traffic Light Verdict Banner + Hear Advice Button */}
                  {cal && (
                    <div className={`${riskBanner.bg} px-5 py-4 flex flex-wrap items-center justify-between gap-3`}>
                      <div className="flex items-center gap-2.5">
                        <riskBanner.Icon className="w-6 h-6 shrink-0" />
                        <span className="text-base sm:text-lg font-extrabold tracking-tight">
                          {riskBanner.label}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => speakText(spokenText, lang)}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-white text-[#1f1a17] text-xs font-extrabold shadow-xs hover:bg-[#faf7f2] cursor-pointer"
                      >
                        <Volume2 className="w-4 h-4 text-[#0f6e62]" />
                        <span>{t.hearAdvice}</span>
                      </button>
                    </div>
                  )}

                  <div className="p-5 space-y-4">
                    {/* Visual Date Comparison */}
                    {cal && ext && !res?.needs_clarification && (
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                        <div className="rounded-2xl bg-[#faf7f2] border border-[#e8dfd3] p-3">
                          <span className="text-[11px] font-bold text-[#6c6057] block">Customer</span>
                          <span className="text-sm font-extrabold">{ext.customer_name}</span>
                        </div>
                        <div className="rounded-2xl bg-[#faf7f2] border border-[#e8dfd3] p-3">
                          <span className="text-[11px] font-bold text-[#6c6057] block">Order</span>
                          <span className="text-sm font-extrabold capitalize">
                            {ext.fabric} {ext.item_type}
                          </span>
                        </div>
                        <div className="rounded-2xl bg-red-50 border border-red-200 p-3">
                          <span className="text-[11px] font-bold text-red-800 block">Asked Date</span>
                          <span className="text-sm font-extrabold text-red-950 flex items-center gap-1">
                            <Calendar className="w-3.5 h-3.5" />
                            {cal.requested_date || "Not set"}
                          </span>
                        </div>
                        <div className="rounded-2xl bg-emerald-50 border border-emerald-300 p-3">
                          <span className="text-[11px] font-bold text-emerald-800 block">Safe Date</span>
                          <span className="text-sm font-extrabold text-emerald-950 flex items-center gap-1">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            {cal.suggested_safe_date}
                          </span>
                        </div>
                      </div>
                    )}

                    {/* Plain explanation */}
                    <p className="text-sm leading-relaxed text-[#1f1a17] font-medium">{turn.text}</p>

                    {/* Ambiguous date confirm */}
                    {ext?.date_ambiguous && ext.date_note && (
                      <div className="rounded-xl bg-amber-50 border border-amber-200 px-3.5 py-2.5 text-xs text-amber-950 flex flex-wrap items-center justify-between gap-2">
                        <span>{ext.date_note}</span>
                        {ext.alternative_date && (
                          <button
                            type="button"
                            onClick={() =>
                              setCustomDates((p) => ({ ...p, [turn.id]: ext.alternative_date || "" }))
                            }
                            className="underline font-bold cursor-pointer"
                          >
                            Use {ext.alternative_date}
                          </button>
                        )}
                      </div>
                    )}

                    {/* Customer / Workshop Memories */}
                    {res && res.recalled_memories.length > 0 && (
                      <div className="rounded-2xl bg-[#fdf8f3] border border-[#f0dcc8] p-3.5 space-y-1.5">
                        <p className="text-xs font-extrabold text-[#b85d19]">
                          💡 Important Things Remembered for {ext?.customer_name || "This Order"}:
                        </p>
                        {(simpleMode ? res.recalled_memories.slice(0, 2) : res.recalled_memories).map((mem) => (
                          <div key={mem.memory_id} className="text-xs text-[#1f1a17] flex items-start justify-between gap-2">
                            <span>• {mem.text}</span>
                            {!simpleMode && (
                              <span className="text-[10px] text-[#8a4714] shrink-0">({mem.source})</span>
                            )}
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Cross-Pillar Warnings (ReturnSense, BazaarBrain, ShopShield) */}
                    {res?.pillar_insights &&
                      ((res.pillar_insights.returnsense?.length || 0) > 0 ||
                        (res.pillar_insights.bazaarbrain?.length || 0) > 0 ||
                        (res.pillar_insights.shopshield?.length || 0) > 0) && (
                        <div className="space-y-1.5 text-xs">
                          {(res.pillar_insights.returnsense || []).map((msg, idx) => (
                            <div key={`rs-${idx}`} className="rounded-xl bg-rose-50 border border-rose-200 px-3 py-2 text-rose-950">
                              <strong>↩️ Return Warning:</strong> {msg}
                            </div>
                          ))}
                          {(res.pillar_insights.bazaarbrain || []).map((msg, idx) => (
                            <div key={`bb-${idx}`} className="rounded-xl bg-sky-50 border border-sky-200 px-3 py-2 text-sky-950">
                              <strong>🌦️ Local Rush/Weather:</strong> {msg}
                            </div>
                          ))}
                          {(res.pillar_insights.shopshield || []).map((msg, idx) => (
                            <div key={`ss-${idx}`} className="rounded-xl bg-amber-50 border border-amber-200 px-3 py-2 text-amber-950">
                              <strong>💰 Price Check:</strong> {msg}
                            </div>
                          ))}
                        </div>
                      )}

                    {/* Technical Evidence & Tool Telemetry (Full Technical View only) */}
                    {!simpleMode && cal && (
                      <div className="space-y-2 border-t border-[#efe6d8] pt-3">
                        <div className="flex flex-wrap gap-1.5 text-[11px]">
                          <span className="px-2 py-0.5 rounded bg-[#faf7f2] border border-[#e8dfd3]">
                            Confidence: {cal.confidence}
                          </span>
                          <span className="px-2 py-0.5 rounded bg-[#faf7f2] border border-[#e8dfd3]">
                            Tier: {cal.match_tier} ({cal.sample_size} orders)
                          </span>
                          {res?.tool_calls_executed && (
                            <span className="px-2 py-0.5 rounded font-mono bg-[#eef6f5] text-[#0b4f47]">
                              Tools: {res.tool_calls_executed.join(", ")}
                            </span>
                          )}
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {cal.evidence_points.map((pt, idx) => (
                            <span key={idx} className="text-[11px] px-2.5 py-1 rounded-lg bg-[#eef6f5] text-[#0b4f47]">
                              {pt}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Giant Yes / Override Action Buttons */}
                    {cal && !res?.needs_clarification && (
                      <div className="border-t border-[#efe6d8] pt-3">
                        {turn.createdOrder ? (
                          <div className="rounded-2xl bg-emerald-50 border border-emerald-300 p-4 flex flex-wrap items-center justify-between gap-3">
                            <div className="text-sm font-bold text-emerald-950">
                              ✅ Saved! Promised for {turn.createdOrder.promised_date}
                            </div>
                            <div className="flex items-center gap-2">
                              <Link
                                href={`/promise/${turn.createdOrder.public_token}`}
                                target="_blank"
                                className="inline-flex items-center gap-1 px-3.5 py-2 rounded-xl bg-white border border-emerald-300 text-emerald-950 text-xs font-bold"
                              >
                                Customer Link <ExternalLink className="w-3.5 h-3.5" />
                              </Link>
                              <Link
                                href="/dashboard"
                                className="px-3.5 py-2 rounded-xl bg-[#0f6e62] text-white text-xs font-bold"
                              >
                                {t.navDashboard}
                              </Link>
                            </div>
                          </div>
                        ) : (
                          <div className="flex flex-wrap items-center gap-2.5">
                            <button
                              type="button"
                              disabled={savingOrderFor === turn.id}
                              onClick={() =>
                                handleConfirmOrder(turn.id, res, cal.suggested_safe_date, "accepted_safe")
                              }
                              className="px-5 py-3.5 rounded-2xl bg-[#0f6e62] hover:bg-[#0c594f] text-white text-sm font-extrabold shadow-xs cursor-pointer disabled:opacity-50"
                            >
                              ✓ {t.acceptSafe} ({cal.suggested_safe_date})
                            </button>

                            {cal.requested_date && cal.requested_date !== cal.suggested_safe_date && (
                              <button
                                type="button"
                                disabled={savingOrderFor === turn.id}
                                onClick={() =>
                                  handleConfirmOrder(turn.id, res, cal.requested_date!, "overrode")
                                }
                                className="px-4 py-3.5 rounded-2xl bg-white hover:bg-[#faf7f2] border border-[#d7cbbd] text-[#1f1a17] text-xs font-bold cursor-pointer disabled:opacity-50"
                              >
                                {t.keepRequested} ({cal.requested_date})
                              </button>
                            )}

                            <div className="flex items-center gap-1.5">
                              <input
                                type="date"
                                value={customDates[turn.id] || cal.suggested_safe_date}
                                onChange={(e) =>
                                  setCustomDates((p) => ({ ...p, [turn.id]: e.target.value }))
                                }
                                className="rounded-xl border border-[#d7cbbd] px-2.5 py-2.5 text-xs bg-white"
                              />
                              <select
                                value={selectedStaff[turn.id] || ""}
                                onChange={(e) =>
                                  setSelectedStaff((p) => ({ ...p, [turn.id]: e.target.value }))
                                }
                                className="rounded-xl border border-[#d7cbbd] px-2.5 py-2.5 text-xs bg-white"
                              >
                                <option value="">Tailor / Worker</option>
                                {staff.map((st) => (
                                  <option key={st.id} value={st.id}>
                                    {st.name}
                                  </option>
                                ))}
                              </select>
                              {customDates[turn.id] && customDates[turn.id] !== cal.suggested_safe_date && (
                                <button
                                  type="button"
                                  disabled={savingOrderFor === turn.id}
                                  onClick={() =>
                                    handleConfirmOrder(turn.id, res, customDates[turn.id], "custom_date")
                                  }
                                  className="px-3.5 py-2.5 rounded-xl bg-[#b85d19] text-white text-xs font-bold cursor-pointer"
                                >
                                  Save Date
                                </button>
                              )}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })
        )}

        {loading && (
          <div className="text-sm text-[#0f6e62] font-bold animate-pulse">
            Checking past orders and memories...
          </div>
        )}
      </div>

      {/* Voice Confirmation Banner */}
      {pendingVoiceTranscript && (
        <div className="rounded-2xl bg-[#eef6f5] border-2 border-[#0f6e62] p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-start gap-3">
            <Volume2 className="w-6 h-6 text-[#0f6e62] shrink-0 mt-0.5" />
            <div>
              <p className="text-xs font-bold text-[#0f6e62]">Heard Your Voice — Please Confirm:</p>
              <p className="text-base font-bold text-[#1f1a17] mt-0.5">&ldquo;{pendingVoiceTranscript}&rdquo;</p>
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() => sendMessage(input)}
              className="px-5 py-3 rounded-xl bg-[#0f6e62] text-white text-sm font-bold cursor-pointer"
            >
              ✓ {t.confirmSend}
            </button>
            <button
              type="button"
              onClick={() => speakText(input, voiceLang)}
              className="px-3.5 py-3 rounded-xl bg-white border border-[#d7cbbd] text-xs font-bold cursor-pointer"
            >
              🔊 {t.hearAdvice}
            </button>
          </div>
        </div>
      )}

      {voiceStatus && <p className="text-xs text-[#0f6e62] font-semibold px-1">{voiceStatus}</p>}
      {error && (
        <div className="rounded-xl bg-red-50 border border-red-200 px-4 py-2.5 text-xs text-red-900 font-medium">
          {error}
        </div>
      )}

      {/* Optional Text Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="bg-white rounded-2xl border border-[#e8dfd3] p-3 shadow-sm flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5"
      >
        <select
          value={voiceLang}
          onChange={(e) => setVoiceLang(e.target.value as "en" | "hi" | "te")}
          aria-label="Voice language"
          className="rounded-xl border border-[#dfd4c5] bg-[#faf7f2] px-3 py-2.5 text-xs font-bold"
        >
          <option value="hi">हिंदी (Hindi)</option>
          <option value="te">తెలుగు (Telugu)</option>
          <option value="en">English</option>
        </select>

        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Or type / paste WhatsApp message here..."
          className="flex-1 rounded-xl border border-[#dfd4c5] bg-[#faf7f2] px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#0f6e62]"
        />

        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-[#0f6e62] hover:bg-[#0c594f] text-white text-sm font-bold shadow-xs cursor-pointer disabled:opacity-50"
        >
          <Send className="w-4 h-4" />
          <span>{t.checkNow}</span>
        </button>
      </form>
    </div>
  );
}
