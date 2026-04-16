import React, { useEffect, useMemo, useState } from "react";
import jsPDF from "jspdf";
import autoTable from "jspdf-autotable";
import {
  askChat,
  demoLogin,
  getAnalytics,
  getChatHistory,
  getChatStatus,
  getHistory,
  getLatest,
  getMlMetrics,
  runCheckup,
  saveProfile,
  trainMlModel,
  uploadTransactions,
} from "./api/client";
import { SetupPage } from "./pages/SetupPage";
import { DashboardPage } from "./pages/DashboardPage";
import { AssistantPage } from "./pages/AssistantPage";
import "./styles.css";

const initialProfile = {
  monthly_income: "",
  monthly_expenses: "",
  total_debt: "",
  total_savings: "",
  emergency_fund_months: "",
  age: "",
  tax_saving_preference: false,
};

function validateProfileInput(profile) {
  const income = Number(profile.monthly_income);
  const expenses = Number(profile.monthly_expenses);
  const debt = Number(profile.total_debt);
  const savings = Number(profile.total_savings);
  const emergency = Number(profile.emergency_fund_months || 0);
  const age = profile.age === "" ? null : Number(profile.age);

  if (!Number.isFinite(income) || income <= 0) return "Monthly income must be greater than 0.";
  if (income > 5000000) return "Monthly income seems unrealistic for this demo. Keep it below 50,00,000.";
  if (!Number.isFinite(expenses) || expenses < 0) return "Monthly expenses must be 0 or more.";
  if (expenses > income * 3) return "Monthly expenses are too high compared to income.";
  if (!Number.isFinite(debt) || debt < 0) return "Total debt must be 0 or more.";
  if (!Number.isFinite(savings) || savings < 0) return "Total savings must be 0 or more.";
  if (!Number.isFinite(emergency) || emergency < 0 || emergency > 36) {
    return "Emergency fund should be between 0 and 36 months.";
  }
  if (age !== null && (!Number.isFinite(age) || age < 18 || age > 100)) {
    return "Age should be between 18 and 100.";
  }
  return null;
}

function getPageFromHash() {
  const hash = window.location.hash || "#/setup";
  if (hash.startsWith("#/dashboard")) return "dashboard";
  if (hash.startsWith("#/assistant")) return "assistant";
  return "setup";
}

export default function App() {
  const [page, setPage] = useState(getPageFromHash());
  const [profile, setProfile] = useState(initialProfile);
  const [goalTitle, setGoalTitle] = useState("Build emergency fund");
  const [goalAmount, setGoalAmount] = useState("100000");
  const [csvFile, setCsvFile] = useState(null);
  const [checkup, setCheckup] = useState(null);
  const [warning, setWarning] = useState("AI-generated insights. This is not financial advice.");
  const [history, setHistory] = useState([]);
  const [status, setStatus] = useState("Initializing secure demo session...");
  const [mlMetrics, setMlMetrics] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [chatMessages, setChatMessages] = useState([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatStatus, setChatStatus] = useState({ mode: "fallback", llm_available: false, response_mode: null });

  const profileHint = useMemo(() => validateProfileInput(profile), [profile]);

  useEffect(() => {
    const onHashChange = () => setPage(getPageFromHash());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  async function refreshAll(syncFromLatest = true) {
    const historyRes = await getHistory();
    setHistory(historyRes.reports || []);

    const latest = await getLatest();
    if (latest.latest) {
      if (syncFromLatest || !checkup) {
        setCheckup((prev) => (syncFromLatest || !prev ? latest.latest : prev));
      }
      setWarning(latest.latest.warning_banner);
    }

    const metrics = await getMlMetrics();
    setMlMetrics(metrics);

    const analyticsPayload = await getAnalytics();
    setAnalytics(analyticsPayload);

    const chat = await getChatHistory();
    setChatMessages(chat.messages || []);

    const chatState = await getChatStatus();
    setChatStatus(chatState);
  }

  useEffect(() => {
    async function bootstrap() {
      try {
        await demoLogin();
        await refreshAll();
        setStatus("Ready");
      } catch (err) {
        setStatus(`Init error: ${err.message}`);
      }
    }
    bootstrap();
  }, []);

  function onProfileChange(e) {
    const { name, type, value, checked } = e.target;
    setProfile((prev) => ({ ...prev, [name]: type === "checkbox" ? checked : value }));
  }

  async function handleAskChat(message) {
    setChatLoading(true);
    try {
      const res = await askChat(message);
      await refreshAll(false);
      setChatStatus({
        mode: res.llm_configured ? "llm" : "fallback",
        llm_available: res.llm_available,
        response_mode: res.mode,
      });
      setStatus(res.mode === "fallback" && res.llm_error
        ? `${res.warning_banner} Fallback used for last response: ${res.llm_error}`
        : res.warning_banner);
    } catch (err) {
      setStatus(`Chat error: ${err.message}`);
    } finally {
      setChatLoading(false);
    }
  }

  async function handleProfileSubmit(e) {
    e.preventDefault();
    const validationError = validateProfileInput(profile);
    if (validationError) {
      setStatus(`Profile error: ${validationError}`);
      return;
    }

    setStatus("Saving profile...");
    try {
      await saveProfile({
        monthly_income: Number(profile.monthly_income),
        monthly_expenses: Number(profile.monthly_expenses),
        total_debt: Number(profile.total_debt),
        total_savings: Number(profile.total_savings),
        emergency_fund_months: Number(profile.emergency_fund_months || 0),
        age: profile.age === "" ? null : Number(profile.age),
        tax_saving_preference: !!profile.tax_saving_preference,
        goals: goalTitle ? [{ title: goalTitle, target_amount: Number(goalAmount || 0) }] : [],
      });
      setStatus("Profile saved");
      await refreshAll(false);
    } catch (err) {
      setStatus(`Profile error: ${err.message}`);
    }
  }

  async function handleUpload() {
    if (!csvFile) {
      setStatus("Choose a CSV file first");
      return;
    }
    setStatus("Uploading transactions...");
    try {
      const res = await uploadTransactions(csvFile);
      setStatus(`Upload done: ${res.inserted} inserted, ${res.duplicates_skipped} duplicates`);
      await refreshAll(false);
    } catch (err) {
      setStatus(`Upload error: ${err.message}`);
    }
  }

  async function handleRunCheckup() {
    setStatus("Running AI + ML checkup...");
    try {
      const res = await runCheckup();
      setCheckup(res);
      setWarning(res.warning_banner);
      await refreshAll(false);
      setStatus("Checkup completed");
      window.location.hash = "#/dashboard";
    } catch (err) {
      setStatus(`Checkup error: ${err.message}`);
    }
  }

  async function handleTrainMl() {
    setStatus("Training ML models...");
    try {
      const res = await trainMlModel();
      setStatus(`ML training complete: accuracy ${res.metrics.risk_accuracy}`);
      await refreshAll();
    } catch (err) {
      setStatus(`ML training error: ${err.message}`);
    }
  }

  function downloadPdfReport() {
    if (!checkup?.report) {
      setStatus("Run checkup first, then download report.");
      return;
    }

    const doc = new jsPDF();
    const pageW = doc.internal.pageSize.getWidth();
    const pageH = doc.internal.pageSize.getHeight();

    doc.setFillColor(14, 124, 102);
    doc.rect(0, 0, pageW, 16, "F");
    doc.setTextColor(255, 255, 255);
    doc.setFontSize(13);
    doc.text("Money Care - Financial Health Report", 14, 10);

    doc.setTextColor(40, 40, 40);
    doc.setFontSize(10);
    doc.text(`Generated: ${new Date().toLocaleString("en-IN")}`, 14, 24);
    doc.setFontSize(11);
    doc.text(`Final Score: ${checkup.report.score}`, 14, 32);
    doc.text(`Risk Level: ${checkup.report.risk_level}`, 14, 38);
    doc.text(`Rule-based Score: ${checkup.rule_based_score ?? "N/A"}`, 14, 44);
    doc.text(`ML Predicted Score: ${checkup.ml_insights?.score ?? "N/A"}`, 14, 50);

    autoTable(doc, {
      startY: 56,
      head: [["Factor", "Weighted Points", "Weight"]],
      body: Object.entries(checkup.score_breakdown?.weighted_points || {}).map(([k, v]) => [
        k.replaceAll("_", " "),
        String(v),
        String(checkup.score_breakdown?.weights?.[k] ?? ""),
      ]),
      headStyles: { fillColor: [14, 124, 102] },
    });

    autoTable(doc, {
      startY: (doc.lastAutoTable?.finalY || 72) + 8,
      head: [["Recommendation", "Priority", "Impact"]],
      body: (checkup.report.recommendations || []).map((r) => [r.title, r.priority, r.impact]),
      headStyles: { fillColor: [14, 124, 102] },
    });

    doc.setFontSize(9);
    doc.setTextColor(90, 90, 90);
    doc.text("Confidential demo report | Money Care", 14, pageH - 8);
    doc.text("This is AI-assisted guidance, not financial advice.", pageW - 78, pageH - 8);
    doc.save("money-care-report.pdf");
  }

  const navItems = [
    { key: "setup", href: "#/setup", label: "Setup" },
    { key: "dashboard", href: "#/dashboard", label: "Dashboard" },
    { key: "assistant", href: "#/assistant", label: "AI Assistant" },
  ];

  return (
    <main className="layout">
      <header className="hero hero-shell">
        <div>
          <h1>Money Care</h1>
          <p>Smart Financial Health Checkup System Using AI</p>
        </div>
        <nav className="top-nav">
          {navItems.map((item) => (
            <a key={item.key} href={item.href} className={page === item.key ? "nav-link nav-link-active" : "nav-link"}>
              {item.label}
            </a>
          ))}
        </nav>
      </header>

      <section className="hero-metrics">
        <article className="metric-card">
          <span className="metric-label">Status</span>
          <strong>{status}</strong>
        </article>
        <article className="metric-card">
          <span className="metric-label">Latest Score</span>
          <strong>{checkup?.report?.score ?? "Not run"}</strong>
        </article>
        <article className="metric-card">
          <span className="metric-label">Advisor Mode</span>
          <strong>{chatStatus.llm_available ? "LLM enabled" : "Fallback mode"}</strong>
        </article>
      </section>

      <p className="warning">{warning}</p>

      {page === "setup" ? (
        <SetupPage
          profileHint={profileHint}
          profile={profile}
          goalTitle={goalTitle}
          goalAmount={goalAmount}
          csvFile={csvFile}
          mlMetrics={mlMetrics}
          checkup={checkup}
          onProfileChange={onProfileChange}
          onGoalTitleChange={setGoalTitle}
          onGoalAmountChange={setGoalAmount}
          onProfileSubmit={handleProfileSubmit}
          onFileSelect={setCsvFile}
          onUpload={handleUpload}
          onTrainMl={handleTrainMl}
          onRunCheckup={handleRunCheckup}
          onDownloadPdf={downloadPdfReport}
        />
      ) : null}

      {page === "dashboard" ? <DashboardPage checkup={checkup} analytics={analytics} history={history} /> : null}

      {page === "assistant" ? (
        <AssistantPage
          messages={chatMessages}
          onAsk={handleAskChat}
          loading={chatLoading}
          chatStatus={chatStatus}
          checkup={checkup}
        />
      ) : null}
    </main>
  );
}
