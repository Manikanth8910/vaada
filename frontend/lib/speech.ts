import type { Lang } from "./types";

const LANG_LOCALES: Record<Lang, string> = {
  en: "en-IN",
  hi: "hi-IN",
  te: "te-IN",
};

export function speakText(text: string, lang: Lang = "en"): void {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = LANG_LOCALES[lang] || "en-IN";
    utter.rate = 0.92; // Slightly slower for clear comprehension
    const voices = window.speechSynthesis.getVoices();
    const match = voices.find((v) => v.lang.toLowerCase().startsWith(lang));
    if (match) utter.voice = match;
    window.speechSynthesis.speak(utter);
  } catch {
    // Gracefully ignore if browser audio is blocked
  }
}

export function stopSpeaking(): void {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
  } catch {
    // ignore
  }
}

export function buildSpokenVerdict(params: {
  lang: Lang;
  risk: "low" | "medium" | "high";
  customerName: string;
  itemType: string;
  safeDate: string;
  requestedDate: string | null;
  memoryTip?: string;
}): string {
  const { lang, risk, customerName, itemType, safeDate, requestedDate, memoryTip } = params;
  if (lang === "hi") {
    const riskWord =
      risk === "high"
        ? "सावधान! यह तारीख बहुत जोखिम भरी है।"
        : risk === "medium"
        ? "ध्यान दें, इसमें थोड़ी देरी हो सकती है।"
        : "यह तारीख सुरक्षित है।";
    const reqPart = requestedDate ? `ग्राहक ने ${requestedDate} मांगा है। ` : "";
    const tipPart = memoryTip ? `याद रखें: ${memoryTip}` : "";
    return `${customerName} के ${itemType} के लिए: ${riskWord} ${reqPart}सुरक्षित तारीख ${safeDate} है। ${tipPart}`;
  }
  if (lang === "te") {
    const riskWord =
      risk === "high"
        ? "జాగ్రత్త! ఈ తేదీకి ఇవ్వడం చాలా కష్టం."
        : risk === "medium"
        ? "కొంచెం ఆలస్యం అయ్యే అవకాశం ఉంది."
        : "ఈ తేదీ సురక్షితంగా ఉంది.";
    const reqPart = requestedDate ? `కస్టమర్ ${requestedDate} అడిగారు. ` : "";
    const tipPart = memoryTip ? `గుర్తుంచుకోండి: ${memoryTip}` : "";
    return `${customerName} ${itemType} ఆర్డర్: ${riskWord} ${reqPart}సురక్షితమైన తేదీ ${safeDate}. ${tipPart}`;
  }
  const riskWord =
    risk === "high"
      ? "Warning! High risk of being late."
      : risk === "medium"
      ? "Be careful, this order may run late."
      : "Safe date to promise.";
  const reqPart = requestedDate ? `Customer asked for ${requestedDate}. ` : "";
  const tipPart = memoryTip ? `Remember: ${memoryTip}` : "";
  return `For ${customerName}'s ${itemType}: ${riskWord} ${reqPart}Safe delivery date is ${safeDate}. ${tipPart}`;
}
