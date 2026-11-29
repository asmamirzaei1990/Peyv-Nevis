import React, { useEffect, useRef, useState } from "react";
import logo from "./assets/logo.jpg";
import {
  UploadCloud, FileAudio, Play, Clock, Cpu, Check, Copy, FileText,
  Tags, Sparkles, X, AudioWaveform, Download, LogIn, UserPlus,
  User, History, LogOut, Languages, LoaderCircle, AlertCircle
} from "lucide-react";
import "./App.css";

const API_BASE_URL = (process.env.REACT_APP_API_BASE_URL || "http://127.0.0.1:8001").replace(/\/$/, "");
const TOKEN_KEY = "peyNevisToken";
const USER_KEY = "peyNevisUser";

const LANGUAGE_LABELS = {
  auto: "تشخیص خودکار (سه‌زبانه)",
  fa: "فارسی",
  en: "انگلیسی (English)",
  ku: "کوردی (سۆرانی / کرمانجی)"
};

const readStored = (key, fallback) => {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; }
  catch { return fallback; }
};

async function apiRequest(path, options = {}) {
  const token = localStorage.getItem(TOKEN_KEY);
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!response.ok) {
    let message = `خطای سرور (${response.status})`;
    try {
      const body = await response.json();
      message = body.detail || body.message || message;
    } catch {}
    throw new Error(message);
  }
  return response;
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString("fa-IR");
}

function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function AuthScreen({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "register") {
        const response = await apiRequest("/api/auth/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email: email.trim(), password })
        });
        await response.json();
      }
      const body = new URLSearchParams();
      body.set("username", email.trim());
      body.set("password", password);
      const response = await apiRequest("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body
      });
      const tokenData = await response.json();
      localStorage.setItem(TOKEN_KEY, tokenData.access_token);
      const meResponse = await apiRequest("/api/auth/me");
      const me = await meResponse.json();
      const user = { id: me.id, email: me.email, name: me.email.split("@")[0] };
      localStorage.setItem(USER_KEY, JSON.stringify(user));
      onLogin(user);
    } catch (err) {
      setError(err.message || "ورود یا ثبت‌نام انجام نشد.");
    } finally {
      setBusy(false);
    }
  };

  return <main className="auth-shell" dir="rtl">
    <form className="auth-card" onSubmit={submit}>
      <img src={logo} alt="لوگوی پیوندنویس" className="logo"/>
      <p className="muted">فضای هوشمند تبدیل و تحلیل فایل‌های صوتی</p>
      <div className="auth-tabs">
        <button type="button" className={mode === "login" ? "active" : ""} onClick={() => { setMode("login"); setError(""); }}><LogIn size={16}/> ورود</button>
        <button type="button" className={mode === "register" ? "active" : ""} onClick={() => { setMode("register"); setError(""); }}><UserPlus size={16}/> ثبت‌نام</button>
      </div>
      <label>ایمیل<input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="name@example.com" required autoComplete="email"/></label>
      <label>رمز عبور<input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="حداقل ۸ کاراکتر" minLength={8} required autoComplete={mode === "login" ? "current-password" : "new-password"}/></label>
      {error && <p className="notice" role="alert">{error}</p>}
      <button className="primary-btn full" type="submit" disabled={busy}>{busy ? "لطفاً صبر کنید..." : mode === "login" ? "ورود به حساب" : "ایجاد حساب کاربری"}</button>
      <p className="auth-note">حساب کاربری و رمز عبور در پایگاه داده سامانه ثبت و بررسی می‌شود.</p>
    </form>
  </main>;
}

export default function App() {
  const [user, setUser] = useState(() => localStorage.getItem(TOKEN_KEY) ? readStored(USER_KEY, null) : null);
  const [page, setPage] = useState("app");
  const [file, setFile] = useState(null);
  const [language, setLanguage] = useState("auto");
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [notice, setNotice] = useState("");
  const [errorNotice, setErrorNotice] = useState(false);
  const [resultData, setResultData] = useState(null);
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [downloadOpen, setDownloadOpen] = useState(false);
  const [processingSeconds, setProcessingSeconds] = useState(null);
  const fileInputRef = useRef(null);

  const loadHistory = async () => {
    setHistoryLoading(true);
    try {
      const response = await apiRequest("/api/history");
      setHistory(await response.json());
    } catch (err) {
      setNotice(err.message);
      setErrorNotice(true);
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    if (user) loadHistory();
  }, [user]);

  const handleFileChange = (selectedFile) => {
    if (!selectedFile) return;
    const valid = /\.(mp3|wav|m4a|mp4|mpeg|mpga|webm|ogg|flac)$/i.test(selectedFile.name);
    if (!valid) {
      setNotice("فرمت فایل پشتیبانی نمی‌شود.");
      setErrorNotice(true);
      return;
    }
    setNotice("");
    setErrorNotice(false);
    setFile(selectedFile);
  };

  const handleProcessAudio = async () => {
    if (!file) {
      setNotice("لطفاً ابتدا یک فایل صوتی انتخاب کنید.");
      setErrorNotice(true);
      return;
    }
    setLoading(true);
    setNotice("فایل در حال ارسال و پردازش است. برای فایل‌های طولانی ممکن است چند دقیقه زمان لازم باشد.");
    setErrorNotice(false);
    const startedAt = Date.now();
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("language", language);
      const response = await apiRequest("/api/audio/upload", { method: "POST", body: form });
      const payload = await response.json();
      const tags = Array.isArray(payload.tags) ? payload.tags.map((tag, index) => ({
        name: typeof tag === "string" ? tag : tag.name,
        color: ["tag-blue", "tag-orange", "tag-green", "tag-pink", "tag-purple"][index % 5]
      })) : [];
      setResultData({
        ...payload,
        selectedLanguage: language,
        tags,
        questions: Array.isArray(payload.questions) ? payload.questions : [],
        elapsedSeconds: ((Date.now() - startedAt) / 1000).toFixed(1)
      });

      setProcessingSeconds(((Date.now() - startedAt) / 1000).toFixed(1));
      setFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      setNotice("پردازش با موفقیت انجام شد.");
      setErrorNotice(false);
      await loadHistory();
    } catch (err) {
      setNotice(err.message || "ارتباط با سرور ناموفق بود.");
      setErrorNotice(true);
    } finally {
      setLoading(false);
    }
  };

  const showHistoryItem = async (id) => {
    try {
      const response = await apiRequest(`/api/history/${id}`);
      setResultData(await response.json());
      setPage("app");
      setNotice("");
      setErrorNotice(false);
    } catch (err) {
      setNotice(err.message);
      setErrorNotice(true);
    }
  };

  const downloadExport = async (format) => {
    if (!resultData?.id) return;
    try {
      const response = await apiRequest(`/api/history/${resultData.id}/download?format=${format}`);
      const blob = await response.blob();
      saveBlob(blob, `classyar_${resultData.id}.${format}`);
      setNotice("دانلود فایل آماده شد.");
      setErrorNotice(false);
    } catch (err) {
      setNotice(err.message);
      setErrorNotice(true);
    } finally {
      setDownloadOpen(false);
    }
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(resultData?.transcript || "");
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setNotice("امکان کپی متن وجود ندارد.");
      setErrorNotice(true);
    }
  };

  const logout = () => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    setUser(null);
    setResultData(null);
    setHistory([]);
    setPage("app");
  };

  if (!user) return <AuthScreen onLogin={setUser}/>;

  const tags = (resultData?.tags || []).map((tag, index) => typeof tag === "string"
    ? { name: tag, color: ["tag-blue", "tag-orange", "tag-green", "tag-pink", "tag-purple"][index % 5] }
    : tag);

  if (page === "profile") return <div className="app-container" dir="rtl">
    <header className="main-header">
      <button className="brand brand-button" onClick={() => setPage("app")}><img src={logo} alt="لوگو" className="logo"/></button>
      <nav className="header-actions"><button onClick={() => setPage("app")}><FileAudio size={17}/> پردازش صوت</button><button onClick={logout}><LogOut size={17}/> خروج</button></nav>
    </header>
    <main className="profile-page">
      <section className="profile-welcome"><div className="avatar"><User size={30}/></div><div><h1>داشبورد کاربری</h1><p>{user.email}</p></div><span className="history-count">{history.length} فایل</span></section>
      <section className="content-card">
        <div className="section-heading"><History/><h2>تاریخچه فایل‌های پردازش‌شده</h2></div>
        {historyLoading ? <p className="empty-state">در حال دریافت تاریخچه...</p> : history.length === 0 ? <p className="empty-state">هنوز فایلی پردازش نکرده‌اید.</p> : <div className="history-list">
          {history.map(item => <article className="history-item" key={item.id}><div className="file-icon"><FileAudio/></div><div className="history-meta"><b dir="ltr">{item.original_filename}</b><small>{formatDate(item.created_at)} · وضعیت: {item.status}</small><p>{item.summary || item.error_message || ""}</p></div><button className="small-btn" onClick={() => showHistoryItem(item.id)}>مشاهده</button></article>)}
        </div>}
      </section>
    </main>
    <footer className="app-footer">© {new Date().getFullYear()} Peyv-Nevis</footer>
  </div>;

  return <div className="app-container" dir="rtl">
    <header className="main-header">
      <img src={logo} alt="لوگو" className="logo"/>
      <div className="header-actions"><span className="header-badge"><Sparkles size={15}/> یادگیری هوشمند، با هر صدا</span><button onClick={() => { loadHistory(); setPage("profile"); }}><User size={17}/> پروفایل</button><button onClick={logout}><LogOut size={17}/> خروج</button></div>
    </header>

    <main className="main-layout">
      <aside className="upload-panel">
        <h2><UploadCloud size={26}/> فایل صوتی خود را آپلود کنید</h2>
        <p className="upload-description">فایل‌های صوتی با فرمت‌های زیر پشتیبانی می‌شوند</p>
        <div className="format-list">{["MP3", "WAV", "M4A", "MP4", "OGG", "FLAC", "WEBM"].map(format => <span key={format}>{format}</span>)}</div>
        <div className={`upload-dropzone ${dragging ? "drag-active" : ""}`} onClick={() => fileInputRef.current?.click()} onDragOver={e => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={e => { e.preventDefault(); setDragging(false); handleFileChange(e.dataTransfer.files?.[0]); }}>
          <UploadCloud size={38}/><p>برای انتخاب فایل کلیک کنید یا فایل را بکشید و رها کنید</p>
          <input ref={fileInputRef} type="file" accept=".mp3,.wav,.m4a,.mp4,.mpeg,.mpga,.webm,.ogg,.flac,audio/*" hidden onChange={e => handleFileChange(e.target.files?.[0])}/>
        </div>
        {file && <div className="selected-file"><div className="file-icon"><AudioWaveform size={24}/></div><div className="file-info"><strong dir="ltr">{file.name}</strong><span>{(file.size / (1024 * 1024)).toFixed(2)} MB</span></div><button className="remove-file" onClick={() => { setFile(null); if (fileInputRef.current) fileInputRef.current.value = ""; }} title="حذف فایل"><X size={17}/></button></div>}
                  <label className="language-label">
            <span><Languages size={17}/> زبان فایل</span>
            <select value={language} onChange={e => setLanguage(e.target.value)} disabled={loading}>
              <option value="auto">تشخیص خودکار (سه‌زبانه)</option>
              <option value="fa">فارسی</option>
              <option value="en">انگلیسی (English)</option>
              <option value="ku">کوردی (سۆرانی / کرمانجی)</option>
            </select>
          </label>
        <button className="process-button" onClick={handleProcessAudio} disabled={loading}>{loading ? <><LoaderCircle className="spin"/> در حال پردازش...</> : <>پردازش فایل <Play size={18}/></>}</button>
        {notice && <p className="notice" role="status">{errorNotice && <AlertCircle size={15}/>} {notice}</p>}
        <p className="api-hint">پردازش با حساب کاربری شما انجام می‌شود و فایل‌ها در تاریخچه اختصاصی ذخیره می‌شوند.</p>
      </aside>

      <section className="results-panel">
        <div className="success-box"><div className="success-icon"><Check size={24}/></div><div><h3>نتایج تحلیل صوت</h3><p>متن پیاده‌سازی‌شده و محتوای آموزشی فایل پس از پردازش نمایش داده می‌شود.</p></div></div>
        <div className="statistics-grid">
          <div className="stat-card"><div className="stat-icon"><Clock/></div><div><span>زمان پردازش این درخواست</span><strong>{resultData?.elapsedSeconds ? `${resultData.elapsedSeconds} ثانیه` : "—"}</strong></div></div>
          <div className="stat-card"><div className="stat-icon"><Cpu/></div><div><span>مدل تحلیل گفتار</span><strong>Whisper</strong></div></div>
          <div className="stat-card"><div className="stat-icon"><AudioWaveform/></div><div><span>زبان پردازش</span><strong>{LANGUAGE_LABELS[resultData?.detected_language || resultData?.selectedLanguage || language]}</strong>
</div></div>
        </div>

        {resultData ? <>
          <div className="content-card transcript-card">
            <div className="section-heading"><FileText size={21}/><h3>متن پیاده‌سازی شده</h3><div className="heading-actions">
              <div className="dropdown-wrap"><button className="download-btn" onClick={() => setDownloadOpen(v => !v)}><Download size={17}/> دانلود خروجی <span>⌄</span></button>{downloadOpen && <div className="dropdown-menu"><button onClick={() => downloadExport("pdf")}>دانلود PDF</button><button onClick={() => downloadExport("docx")}>دانلود Word</button></div>}</div>
              <button className="copy-button" onClick={handleCopy} title="کپی متن">{copied ? <Check size={18}/> : <Copy size={18}/>}</button>
            </div></div>
            <p className="transcript-text">{resultData.transcript || "متنی برای نمایش وجود ندارد."}</p>
          </div>
          {resultData.corrected_text && resultData.corrected_text !== resultData.transcript && <div className="content-card"><div className="section-heading"><Check size={20}/><h3>متن اصلاح‌شده</h3></div><p className="transcript-text">{resultData.corrected_text}</p></div>}
          <div className="result-section"><div className="section-heading"><FileText size={20}/><h3>خلاصه</h3></div><div className="summary-box">{resultData.summary || "خلاصه‌ای ثبت نشده است."}</div></div>
          <div className="result-section"><div className="section-heading"><Tags size={20}/><h3>تگ‌ها</h3></div><div className="tags-list">{tags.map((tag, i) => <span key={`${tag.name}-${i}`} className={`result-tag ${tag.color || "tag-blue"}`}>{tag.name}</span>)}</div></div>
          <div className="result-section"><div className="section-heading"><FileText size={20}/><h3>سؤالات مروری</h3></div><div className="questions-list">{(resultData.questions || []).map((question, i) => <div className="question-item" key={i}><span className="question-number">{i + 1}</span><p>{question}</p></div>)}</div></div>
        </> : <div className="content-card empty-state">برای شروع، یک فایل صوتی انتخاب و روی «پردازش فایل» کلیک کنید. نتیجه واقعی پس از اتصال به بک‌اند در این قسمت نمایش داده می‌شود.</div>}
      </section>
    </main>
    <footer className="app-footer">© {new Date().getFullYear()} Peyv-Nevis — سامانه هوشمند تبدیل و تحلیل صوت</footer>
  </div>;
}
