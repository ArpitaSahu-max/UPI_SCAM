import { useEffect, useRef, useState } from "react";
import jsQR from "jsqr";

const isLocalHost =
  typeof window !== "undefined" &&
  (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1");
const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  (isLocalHost ? "http://127.0.0.1:8000" : "/api")
).replace(/\/$/, "");
const MAX_IMAGE_BYTES = 10 * 1024 * 1024; // 10 MB

const css = `
@import url('https://fonts.googleapis.com/css2?family=Mukta:wght@400;600;800&display=swap');
body{margin:0;background:linear-gradient(180deg,#EEF2FA 0%,#E4ECFA 100%);min-height:100vh}
.app{font-family:Mukta,sans-serif;color:#14213D;max-width:440px;margin:auto;padding:16px 16px 28px;font-size:18px;min-height:100vh;display:flex;flex-direction:column;box-sizing:border-box}
.top{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:4px}
.top-left{display:flex;align-items:center;gap:8px;min-width:0}
.brand{font-weight:800;font-size:19px;color:#14213D;letter-spacing:-.01em;white-space:nowrap}
h1{font-size:30px;line-height:1.2;margin:12px 0 8px}
button,a.btn,textarea{font:inherit;width:100%;box-sizing:border-box;border-radius:12px;padding:13px 14px;margin-top:12px}
button,a.btn{display:block;border:2px solid #1F4FD8;background:#fff;color:#1F4FD8;font-weight:600;text-align:center;text-decoration:none;cursor:pointer;transition:transform .12s,box-shadow .15s,background .15s}
button:active:not(:disabled){transform:translateY(1px)}
button:disabled{opacity:.6;cursor:not-allowed}
.primary,a.btn{background:#1F4FD8!important;color:#fff!important}
.top button{width:auto;margin:0;padding:6px 13px;font-size:15px;border-radius:10px}
.back-arrow{width:auto;margin:0;padding:5px 11px!important;font-size:20px!important;line-height:1.1;border:2px solid #CBD5EA!important;color:#14213D!important;background:#fff!important;border-radius:10px!important;min-width:42px;display:inline-flex!important;align-items:center;justify-content:center}
.back-arrow:hover{border-color:#1F4FD8!important;color:#1F4FD8!important}
.welcome{flex:1;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:24px 6px 12px;animation:fadeUp .45s cubic-bezier(.2,.8,.2,1)}
@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}
.beware-pill{display:inline-flex;align-items:center;gap:7px;background:#FFF4D6;color:#7C4D00;border:1.5px solid #F0B429;border-radius:999px;padding:6px 16px;font-size:14px;font-weight:700;letter-spacing:.02em;text-transform:uppercase;box-shadow:0 2px 8px rgba(240,180,41,.18)}
.hero-card{margin-top:20px;width:100%;box-sizing:border-box;background:#fff;border:1px solid #D8E2F3;border-radius:22px;padding:28px 22px 24px;box-shadow:0 14px 34px rgba(20,33,61,.08)}
.shield-wrap{width:76px;height:76px;margin:0 auto 14px;border-radius:22px;background:linear-gradient(145deg,#2B61EE,#14369E);display:grid;place-items:center;box-shadow:0 10px 22px rgba(31,79,216,.28)}
.hero-card h1{font-size:27px;line-height:1.25;margin:0 0 10px;color:#14213D;font-weight:800;letter-spacing:-.015em}
.hero-sub{color:#4B5575;font-size:16px;line-height:1.45;margin:0 0 18px}
.trust-strip{display:flex;justify-content:center;flex-wrap:wrap;gap:8px;margin-bottom:4px}
.trust-chip{font-size:13px;font-weight:600;color:#1E3A8A;background:#EEF3FF;border-radius:999px;padding:4px 10px}
.cta-btn{margin-top:18px;padding:15px 18px;font-size:18px;border-radius:14px;box-shadow:0 8px 18px rgba(31,79,216,.24)}
.home-alert{display:flex;align-items:center;gap:8px;background:#FFF4D6;color:#7C4D00;border:1px solid #F0B429;border-radius:12px;padding:9px 12px;font-size:15px;font-weight:600;margin-top:12px}
textarea{border:2px solid #9AA7C2;min-height:130px;resize:vertical}
.row{display:flex;gap:8px;margin-top:10px}
.row button,.row label.btn{margin-top:0;padding:10px 10px;font-size:15px;flex:1;min-height:46px;display:flex;align-items:center;justify-content:center;gap:6px;border:2px solid #1F4FD8;border-radius:12px;background:#fff;color:#1F4FD8;font-weight:600;cursor:pointer;box-sizing:border-box}
.row button.clear-btn{flex:0 0 auto;padding:10px 12px;border-color:#9AA7C2;color:#4B5575}
.dropzone{margin-top:12px;border:2px dashed #7D91C4;border-radius:14px;background:#fff;padding:16px 14px;text-align:center;cursor:pointer;transition:background .15s,border-color .15s}
.dropzone.drag{border-color:#1F4FD8;background:#DCE7FF}
.dropzone strong{display:block;font-size:17px;color:#14213D}
.dropzone span{display:block;font-size:14px;color:#4B5575;margin-top:2px}
.preview{margin-top:12px;background:#fff;border:1px solid #D5DDEC;border-radius:14px;padding:10px}
.preview-head{display:flex;justify-content:space-between;align-items:center;font-size:14px;color:#4B5575;margin-bottom:8px;gap:8px}
.preview-head span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.preview-head button{width:auto;margin:0;padding:4px 10px;font-size:13px;border-color:#9AA7C2;color:#4B5575}
.preview img{display:block;width:100%;max-height:220px;object-fit:contain;border-radius:8px;background:#F4F6FC}
.status{margin-top:10px;padding:10px 12px;border-radius:10px;background:#DCE7FF;color:#14213D;font-size:15px;font-weight:600}
.status.ok{background:#E5F6EC;color:#14532D}
.progress{height:8px;background:#C5D5FA;border-radius:99px;margin-top:6px;overflow:hidden}
.progress > div{height:100%;background:#1F4FD8;transition:width .2s}
.signal{border-radius:16px;padding:24px;font-size:28px;font-weight:800;margin-top:12px}
.signal small{display:block;font-size:15px;font-weight:600;margin-top:4px;opacity:.92}
.red{background:#B3261E;color:#fff}.yellow{background:#F5B700;color:#14213D}.none{background:#D5DDEC;color:#14213D}
.card{background:#fff;border:1px solid #D5DDEC;border-radius:14px;padding:14px 16px;margin-top:12px;overflow-wrap:anywhere}
.card h2{font-size:18px;margin:0 0 6px}
.card ul,.card ol{margin:4px 0 0;padding-left:20px}
.card li{margin:4px 0}
.quote{background:#FFF8E7;border-left:4px solid #E09F00;border-radius:10px;padding:12px 14px;margin-top:12px;font-style:italic;font-size:16px}
.meta{font-size:13px;color:#4B5575;margin-top:10px;text-align:center}
.notice{font-size:14px;color:#4B5575;margin-top:10px}
.err{color:#B3261E;font-weight:600;margin-top:10px}
`;

const T = {
  en: {
    beware: "Beware of UPI Scams",
    welcomeTitle: "We are here to help protect you from UPI scams",
    welcomeSub: "Verify suspicious messages, links, phone numbers, QR codes, and payment screenshots before you pay.",
    trust1: "Private & local scan",
    trust2: "No login needed",
    trust3: "Instant check",
    getStarted: "Get Started →",
    backAria: "Return to previous page",
    title: "Check before you pay",
    paste: "Check message, link, phone or image",
    paid: "I already paid",
    hint: "Paste the message, link, phone number, QR text, or Ctrl+V a screenshot here",
    pasteBtn: "Paste",
    uploadBtn: "Upload JPG / PNG",
    clearBtn: "Clear",
    removeImg: "Remove",
    dropTitle: "Drop a JPG or PNG image here",
    dropSub: "Supports QR codes & payment/SMS screenshots (read privately in your browser)",
    scanningQr: "Scanning image for QR code…",
    qrFound: "QR code decoded! Ready to check.",
    readingOcr: "Reading text from image (OCR)…",
    ocrDone: "Text extracted from image. Review below and click Check now.",
    ocrEmpty: "No QR code or readable text found in this image. Try a clearer image or paste text manually.",
    ocrFail: "Could not read text from image. You can paste or type the text manually below.",
    badFile: "Please upload a JPG or PNG image (max 10 MB).",
    pasteHint: "Clipboard access blocked — press Ctrl+V to paste text or an image.",
    pasteEmpty: "Clipboard is empty.",
    copyBtn: "Copy result",
    copied: "Copied!",
    copyFail: "Could not copy automatically.",
    check: "Check now",
    checking: "Checking…",
    back: "Back",
    red: "Stop. Likely a scam",
    yellow: "Be careful",
    none: "No red flags found",
    score: "Heuristic score",
    why: "Why",
    actions: "What to do now",
    upiTitle: "Parsed UPI details (unverified)",
    to: "Payee",
    amount: "Amount",
    notFixed: "Not fixed",
    tip: "Never enter your UPI PIN to receive money.",
    call: "Call 1930 now",
    report: "Open cybercrime.gov.in",
    steps: [
      "Call your bank and report the payment.",
      "Report it at cybercrime.gov.in.",
      "Keep screenshots and the transaction ID.",
    ],
    fail: "Could not check. Do not pay until you verify.",
    advisory: "Advisory only: cannot read SMS, verify payee identity, or stop a payment.",
  },
  hi: {
    beware: "UPI ठगी से सावधान रहें",
    welcomeTitle: "UPI ठगी से आपकी सुरक्षा के लिए हम यहाँ हैं",
    welcomeSub: "पैसे भेजने से पहले संदिग्ध संदेश, लिंक, फ़ोन नंबर, QR कोड और भुगतान स्क्रीनशॉट की जाँच करें।",
    trust1: "निजी और सुरक्षित स्कैन",
    trust2: "लॉगिन की ज़रूरत नहीं",
    trust3: "तुरंत जाँच",
    getStarted: "शुरू करें →",
    backAria: "पिछले पेज पर लौटें",
    title: "पैसे भेजने से पहले जाँचें",
    paste: "संदेश, लिंक, नंबर या इमेज जाँचें",
    paid: "मैंने पैसे भेज दिए",
    hint: "संदेश, लिंक, फ़ोन नंबर, QR टेक्स्ट पेस्ट करें या स्क्रीनशॉट Ctrl+V करें",
    pasteBtn: "पेस्ट करें",
    uploadBtn: "JPG / PNG अपलोड",
    clearBtn: "साफ़ करें",
    removeImg: "हटाएँ",
    dropTitle: "JPG या PNG इमेज यहाँ छोड़ें",
    dropSub: "QR कोड और SMS/पेमेंट स्क्रीनशॉट दोनों (आपके ब्राउज़र में निजी रूप से पढ़ा जाता है)",
    scanningQr: "इमेज में QR कोड स्कैन हो रहा है…",
    qrFound: "QR कोड पढ़ लिया गया! जाँच के लिए तैयार।",
    readingOcr: "इमेज से टेक्स्ट पढ़ा जा रहा है (OCR)…",
    ocrDone: "इमेज से टेक्स्ट निकाल लिया गया। नीचे देखकर 'अभी जाँचें' दबाएँ।",
    ocrEmpty: "इस इमेज में QR कोड या साफ़ टेक्स्ट नहीं मिला। साफ़ इमेज डालें या टेक्स्ट खुद पेस्ट करें।",
    ocrFail: "इमेज से टेक्स्ट नहीं पढ़ा जा सका। आप नीचे टेक्स्ट खुद पेस्ट या लिख सकते हैं।",
    badFile: "कृपया JPG या PNG इमेज अपलोड करें (अधिकतम 10 MB)।",
    pasteHint: "क्लिपबोर्ड अनुमति नहीं मिली — टेक्स्ट या इमेज पेस्ट करने के लिए Ctrl+V दबाएँ।",
    pasteEmpty: "क्लिपबोर्ड खाली है।",
    copyBtn: "परिणाम कॉपी करें",
    copied: "कॉपी हो गया!",
    copyFail: "ऑटोमैटिक कॉपी नहीं हो सका।",
    check: "अभी जाँचें",
    checking: "जाँच हो रही है…",
    back: "वापस",
    red: "रुकें। यह धोखा हो सकता है",
    yellow: "सावधान रहें",
    none: "कोई खतरे का संकेत नहीं मिला",
    score: "अनुमानित स्कोर",
    why: "क्यों",
    actions: "अब क्या करें",
    upiTitle: "UPI विवरण (असत्यापित)",
    to: "प्राप्तकर्ता",
    amount: "रकम",
    notFixed: "तय नहीं",
    tip: "पैसे पाने के लिए UPI PIN कभी न डालें।",
    call: "अभी 1930 पर कॉल करें",
    report: "cybercrime.gov.in खोलें",
    steps: [
      "अपने बैंक को फ़ोन करके भुगतान की जानकारी दें।",
      "cybercrime.gov.in पर शिकायत करें।",
      "स्क्रीनशॉट और ट्रांज़ैक्शन ID संभालकर रखें।",
    ],
    fail: "जाँच नहीं हो सकी। पुष्टि किए बिना पैसे न भेजें।",
    advisory: "केवल सलाह के लिए: यह SMS नहीं पढ़ सकता, पहचान सत्यापित नहीं कर सकता और भुगतान नहीं रोक सकता।",
  },
};

function detectInputType(content) {
  const trimmed = content.trim();
  if (/^upi:\/\//i.test(trimmed)) return "upi";
  if (/^https?:\/\/\S+$/i.test(trimmed)) return "link";
  if (/^\+?\d[\d\s\-()]{6,18}\d$/.test(trimmed)) return "phone";
  return "text";
}

function mapRiskLevel(risk) {
  if (risk === "high") return "red";
  if (risk === "medium") return "yellow";
  return "none";
}

async function checkWithBackend(content, language) {
  const res = await fetch(`${API_BASE}/check`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      type: detectInputType(content),
      content: content.trim(),
      language,
    }),
  });
  const data = await res.json();
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail;
    throw new Error(detail || `HTTP ${res.status}`);
  }
  return {
    ...data,
    signal: mapRiskLevel(data.risk),
  };
}

function isAllowedImage(file, fromClipboard = false) {
  if (!file) return false;
  const type = (file.type || "").toLowerCase();
  const name = (file.name || "").toLowerCase();
  if (fromClipboard && type.startsWith("image/")) return true;
  if (type === "image/jpeg" || type === "image/png") return true;
  return /\.(jpe?g|png)$/i.test(name);
}

function decodeQrFromFile(file) {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      try {
        const scale = Math.min(1, 1200 / Math.max(img.width, img.height));
        const canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round(img.width * scale));
        canvas.height = Math.max(1, Math.round(img.height * scale));
        const ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const code = jsQR(imgData.data, imgData.width, imgData.height);
        resolve(code ? code.data : null);
      } catch {
        resolve(null);
      } finally {
        URL.revokeObjectURL(url);
      }
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      resolve(null);
    };
    img.src = url;
  });
}

async function readTextWithOcr(file, lang, onProgress) {
  const { createWorker } = await import("tesseract.js");
  const ocrLang = lang === "hi" ? "eng+hin" : "eng";
  const worker = await createWorker(ocrLang, 1, {
    logger: (m) => {
      if (m.status === "recognizing text" && typeof m.progress === "number") {
        onProgress(Math.round(m.progress * 100));
      }
    },
  });
  try {
    const { data } = await worker.recognize(file);
    return (data?.text || "").trim();
  } finally {
    await worker.terminate();
  }
}

export default function App() {
  const [lang, setLang] = useState("en");
  const [screen, setScreen] = useState("welcome");
  const [history, setHistory] = useState([]);
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);
  const [emergency, setEmergency] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Image / clipboard states
  const [previewUrl, setPreviewUrl] = useState("");
  const [imageName, setImageName] = useState("");
  const [scanStatus, setScanStatus] = useState("");
  const [scanDone, setScanDone] = useState(false);
  const [ocrProgress, setOcrProgress] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [copyMsg, setCopyMsg] = useState("");

  const fileInputRef = useRef(null);
  const previewRef = useRef("");
  const t = T[lang];

  function clearImage() {
    if (previewRef.current) {
      URL.revokeObjectURL(previewRef.current);
      previewRef.current = "";
    }
    setPreviewUrl("");
    setImageName("");
    setScanStatus("");
    setScanDone(false);
    setOcrProgress(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  useEffect(() => {
    return () => {
      if (previewRef.current) URL.revokeObjectURL(previewRef.current);
    };
  }, []);

  useEffect(() => {
    if (screen !== "paid") return;
    let active = true;
    fetch(`${API_BASE}/emergency-guidance?language=${lang}`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (active) setEmergency(data);
      })
      .catch(() => {
        if (active) setEmergency(null);
      });
    return () => {
      active = false;
    };
  }, [screen, lang]);

  async function processImageFile(file, fromClipboard = false) {
    setError("");
    setScanDone(false);
    setOcrProgress(null);

    if (!isAllowedImage(file, fromClipboard) || file.size > MAX_IMAGE_BYTES) {
      setError(t.badFile);
      return;
    }

    if (previewRef.current) URL.revokeObjectURL(previewRef.current);
    const nextUrl = URL.createObjectURL(file);
    previewRef.current = nextUrl;
    setPreviewUrl(nextUrl);
    setImageName(file.name || (fromClipboard ? "pasted-image.png" : "image"));

    // 1. Try decoding QR code first (instant, works offline)
    setScanStatus(t.scanningQr);
    const qrData = await decodeQrFromFile(file);
    if (qrData) {
      setText(qrData);
      setScanStatus(t.qrFound);
      setScanDone(true);
      setOcrProgress(null);
      return;
    }

    // 2. Fall back to client-side OCR for SMS / chat / payment screenshots
    setScanStatus(t.readingOcr);
    setOcrProgress(0);
    try {
      const extracted = await readTextWithOcr(file, lang, (pct) => setOcrProgress(pct));
      setOcrProgress(null);
      if (extracted) {
        setText(extracted);
        setScanStatus(t.ocrDone);
        setScanDone(true);
      } else {
        setScanStatus("");
        setError(t.ocrEmpty);
      }
    } catch {
      setOcrProgress(null);
      setScanStatus("");
      setError(t.ocrFail);
    }
  }

  // Global Ctrl+V listener while on the input screen (supports images & text)
  useEffect(() => {
    if (screen !== "input") return;
    function onPaste(e) {
      const items = e.clipboardData?.items;
      if (items) {
        for (const item of items) {
          if (item.type && item.type.startsWith("image/")) {
            const file = item.getAsFile();
            if (file) {
              e.preventDefault();
              processImageFile(file, true);
              return;
            }
          }
        }
      }
      // If user pasted text outside textarea, fill it automatically
      if (e.target?.tagName !== "TEXTAREA") {
        const pastedText = e.clipboardData?.getData("text");
        if (pastedText) {
          e.preventDefault();
          setText((prev) => (prev ? `${prev}\n${pastedText}` : pastedText));
          setError("");
        }
      }
    }
    window.addEventListener("paste", onPaste);
    return () => window.removeEventListener("paste", onPaste);
  });

  async function handlePasteButton() {
    setError("");
    if (navigator.clipboard?.read) {
      try {
        const items = await navigator.clipboard.read();
        for (const item of items) {
          const imgType = item.types.find((tp) => tp.startsWith("image/"));
          if (imgType) {
            const blob = await item.getType(imgType);
            const ext = imgType.includes("jpeg") ? "jpg" : "png";
            const file = new File([blob], `clipboard.${ext}`, { type: imgType });
            await processImageFile(file, true);
            return;
          }
        }
        for (const item of items) {
          if (item.types.includes("text/plain")) {
            const blob = await item.getType("text/plain");
            const clipText = (await blob.text()).trim();
            if (clipText) {
              setText(clipText);
              return;
            }
          }
        }
        setError(t.pasteEmpty);
        return;
      } catch {
        // Fall through to readText()
      }
    }
    if (navigator.clipboard?.readText) {
      try {
        const clipText = (await navigator.clipboard.readText()).trim();
        if (clipText) setText(clipText);
        else setError(t.pasteEmpty);
        return;
      } catch {
        // Fall through to friendly Ctrl+V hint
      }
    }
    setError(t.pasteHint);
  }

  async function handleCopyResult() {
    if (!result) return;
    const summary = [
      `UPI Kavach — ${t[result.signal]} (${t.score}: ${result.risk_score}/100)`,
      result.reasons?.length ? `\n${t.why}:\n- ${result.reasons.join("\n- ")}` : "",
      result.actions?.length ? `\n${t.actions}:\n${result.actions.map((a, i) => `${i + 1}. ${a}`).join("\n")}` : "",
      result.consolation_quote ? `\n“${result.consolation_quote}”` : "",
      `\n${t.advisory}`,
    ]
      .filter(Boolean)
      .join("\n");
    try {
      await navigator.clipboard.writeText(summary);
      setCopyMsg(t.copied);
    } catch {
      setCopyMsg(t.copyFail);
    }
    setTimeout(() => setCopyMsg(""), 2200);
  }

  function goTo(nextScreen) {
    setError("");
    setHistory((prev) => (prev[prev.length - 1] === screen ? prev : [...prev, screen]));
    setScreen(nextScreen);
  }

  function goBack() {
    setError("");
    setCopyMsg("");
    if (!history.length) {
      setScreen("welcome");
      return;
    }
    const prevScreen = history[history.length - 1];
    setHistory((prev) => prev.slice(0, -1));
    setScreen(prevScreen);
  }

  async function runCheck(content, targetLang, pushHistory = true) {
    setBusy(true);
    setError("");
    try {
      const data = await checkWithBackend(content, targetLang);
      setResult(data);
      if (pushHistory) goTo("result");
    } catch (err) {
      setError(err?.message && !/failed to fetch/i.test(err.message) ? err.message : t.fail);
    }
    setBusy(false);
  }

  function toggleLang() {
    const nextLang = lang === "en" ? "hi" : "en";
    setLang(nextLang);
    if (screen === "result" && text.trim()) {
      runCheck(text, nextLang, false);
    }
  }

  const home = () => {
    setHistory(["welcome"]);
    setScreen("home");
    setText("");
    setResult(null);
    setError("");
    setCopyMsg("");
    clearImage();
  };

  function onDrop(e) {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer?.files?.[0];
    if (file) processImageFile(file, false);
  }

  return (
    <div className="app">
      <style>{css}</style>
      <div className="top">
        <div className="top-left">
          {screen !== "welcome" && (
            <button
              type="button"
              className="back-arrow"
              onClick={goBack}
              aria-label={t.backAria}
              title={t.back}
            >
              ←
            </button>
          )}
          <span className="brand">UPI Kavach</span>
        </div>
        <button onClick={toggleLang}>{lang === "en" ? "हिन्दी" : "English"}</button>
      </div>

      {screen === "welcome" && (
        <section className="welcome" aria-label={t.welcomeTitle}>
          <div className="beware-pill" role="alert">
            <span aria-hidden="true">⚠️</span>
            <span>{t.beware}</span>
          </div>

          <div className="hero-card">
            <div className="shield-wrap" aria-hidden="true">
              <svg width="38" height="38" viewBox="0 0 24 24" fill="none">
                <path
                  d="M12 2L4 5.5V11.2C4 16.5 7.4 21.1 12 22.5C16.6 21.1 20 16.5 20 11.2V5.5L12 2Z"
                  fill="rgba(255,255,255,0.18)"
                  stroke="#FFFFFF"
                  strokeWidth="1.8"
                  strokeLinejoin="round"
                />
                <path
                  d="M8.5 12.2L10.9 14.6L15.8 9.6"
                  stroke="#FFFFFF"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
            <h1>{t.welcomeTitle}</h1>
            <p className="hero-sub">{t.welcomeSub}</p>
            <div className="trust-strip">
              <span className="trust-chip">✓ {t.trust1}</span>
              <span className="trust-chip">✓ {t.trust2}</span>
              <span className="trust-chip">✓ {t.trust3}</span>
            </div>
            <button className="primary cta-btn" onClick={() => goTo("home")}>
              {t.getStarted}
            </button>
          </div>

          <p className="notice">{t.advisory}</p>
        </section>
      )}

      {screen === "home" && (
        <>
          <div className="home-alert">
            <span aria-hidden="true">⚠️</span>
            <span>{t.beware}</span>
          </div>
          <h1>{t.title}</h1>
          <p>{t.tip}</p>
          <button className="primary" onClick={() => goTo("input")}>
            {t.paste}
          </button>
          <button onClick={() => goTo("paid")}>{t.paid}</button>
          <p className="notice">{t.advisory}</p>
        </>
      )}

      {screen === "input" && (
        <>
          <div
            className={"dropzone" + (dragging ? " drag" : "")}
            role="button"
            tabIndex={0}
            aria-label={t.dropTitle}
            onClick={() => fileInputRef.current?.click()}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                fileInputRef.current?.click();
              }
            }}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <strong>🖼️ {t.dropTitle}</strong>
            <span>{t.dropSub}</span>
            <input
              ref={fileInputRef}
              type="file"
              accept=".jpg,.jpeg,.png,image/jpeg,image/png"
              hidden
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) processImageFile(file, false);
              }}
            />
          </div>

          {previewUrl && (
            <div className="preview">
              <div className="preview-head">
                <span>{imageName}</span>
                <button type="button" onClick={clearImage}>
                  {t.removeImg}
                </button>
              </div>
              <img src={previewUrl} alt="Uploaded preview" />
            </div>
          )}

          {scanStatus && (
            <div className={"status" + (scanDone ? " ok" : "")} role="status">
              {scanStatus}
              {ocrProgress !== null && (
                <div className="progress">
                  <div style={{ width: `${ocrProgress}%` }} />
                </div>
              )}
            </div>
          )}

          <div className="row">
            <button type="button" onClick={handlePasteButton}>
              📋 {t.pasteBtn}
            </button>
            <button type="button" onClick={() => fileInputRef.current?.click()}>
              📁 {t.uploadBtn}
            </button>
            {(text || previewUrl) && (
              <button
                type="button"
                className="clear-btn"
                onClick={() => {
                  setText("");
                  setError("");
                  clearImage();
                }}
              >
                {t.clearBtn}
              </button>
            )}
          </div>

          <textarea
            aria-label={t.hint}
            placeholder={t.hint}
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <button
            className="primary"
            disabled={!text.trim() || busy || ocrProgress !== null}
            onClick={() => runCheck(text, lang)}
          >
            {busy ? t.checking : t.check}
          </button>
          {error && (
            <p className="err" role="alert">
              {error}
            </p>
          )}
          <button onClick={goBack}>← {t.back}</button>
        </>
      )}

      {screen === "result" && result && (
        <>
          <div className={"signal " + result.signal} role="status">
            {t[result.signal]}
            <small>
              {t.score}: {result.risk_score}/100
            </small>
          </div>

          {result.payment_details && (
            <div className="card">
              <h2>{t.upiTitle}</h2>
              <div>
                <strong>{t.to}:</strong> {result.payment_details.payee_name || result.payment_details.payee_vpa}
                {result.payment_details.payee_name && result.payment_details.payee_vpa
                  ? ` (${result.payment_details.payee_vpa})`
                  : ""}
              </div>
              <div>
                <strong>{t.amount}:</strong>{" "}
                {result.payment_details.amount
                  ? `${result.payment_details.currency === "INR" || !result.payment_details.currency ? "₹" : result.payment_details.currency + " "}${result.payment_details.amount}`
                  : t.notFixed}
              </div>
              {result.payment_details.warnings?.length > 0 && (
                <ul>
                  {result.payment_details.warnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {result.reasons?.length > 0 && (
            <div className="card">
              <h2>{t.why}</h2>
              <ul>
                {result.reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>
          )}

          {result.actions?.length > 0 && (
            <div className="card">
              <h2>{t.actions}</h2>
              <ol>
                {result.actions.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ol>
            </div>
          )}

          {result.consolation_quote && <div className="quote">“{result.consolation_quote}”</div>}

          <div className="meta">
            {result.scam_type} • {result.analysis_method}
          </div>

          <button type="button" onClick={handleCopyResult}>
            {copyMsg || `📋 ${t.copyBtn}`}
          </button>
          <button onClick={() => goTo("paid")}>{t.paid}</button>
          <button onClick={home}>{t.title}</button>
        </>
      )}

      {screen === "paid" && (
        <>
          <a className="btn" href={`tel:${emergency?.helpline || "1930"}`}>
            {t.call}
          </a>
          <div className="card">
            <ol>
              {(emergency?.steps || t.steps).map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ol>
          </div>
          {emergency?.consolation_quote && <div className="quote">“{emergency.consolation_quote}”</div>}
          <a
            className="btn"
            href={emergency?.portal_url || "https://cybercrime.gov.in"}
            target="_blank"
            rel="noopener noreferrer"
          >
            {t.report}
          </a>
          <p className="notice">{emergency?.disclaimer || t.advisory}</p>
          <button onClick={goBack}>← {t.back}</button>
        </>
      )}
    </div>
  );
}
