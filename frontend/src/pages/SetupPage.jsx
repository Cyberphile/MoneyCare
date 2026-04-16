import React from "react";
import { formatINR } from "../utils/formatters";

export function SetupPage({
  profileHint,
  profile,
  goalTitle,
  goalAmount,
  csvFile,
  mlMetrics,
  checkup,
  onProfileChange,
  onGoalTitleChange,
  onGoalAmountChange,
  onProfileSubmit,
  onFileSelect,
  onUpload,
  onTrainMl,
  onRunCheckup,
  onDownloadPdf,
}) {
  return (
    <>
      <section className="card">
        <h2>Onboarding Financial Profile</h2>
        {profileHint ? <p className="validation-hint">{profileHint}</p> : <p className="small-text">Use realistic values for reliable insights.</p>}
        <form className="grid" onSubmit={onProfileSubmit}>
          <label>Monthly Income<input name="monthly_income" type="number" min="1" max="5000000" value={profile.monthly_income} onChange={onProfileChange} required /></label>
          <label>Monthly Expenses<input name="monthly_expenses" type="number" min="0" max="5000000" value={profile.monthly_expenses} onChange={onProfileChange} required /></label>
          <label>Total Debt<input name="total_debt" type="number" min="0" max="100000000" value={profile.total_debt} onChange={onProfileChange} required /></label>
          <label>Total Savings<input name="total_savings" type="number" min="0" max="100000000" value={profile.total_savings} onChange={onProfileChange} required /></label>
          <label>Emergency Fund (months)<input name="emergency_fund_months" type="number" min="0" max="36" step="0.1" value={profile.emergency_fund_months} onChange={onProfileChange} /></label>
          <label>Age<input name="age" type="number" min="18" max="100" value={profile.age} onChange={onProfileChange} /></label>
          <label className="checkbox-label">Tax-Saving Preference<input name="tax_saving_preference" type="checkbox" checked={!!profile.tax_saving_preference} onChange={onProfileChange} /></label>
          <label>Goal Title<input value={goalTitle} onChange={(e) => onGoalTitleChange(e.target.value)} /></label>
          <label>Goal Amount<input type="number" min="0" max="100000000" value={goalAmount} onChange={(e) => onGoalAmountChange(e.target.value)} /></label>
          <button type="submit">Save Profile</button>
        </form>
      </section>

      <section className="card">
        <h2>Upload Transactions CSV</h2>
        <p>Headers required: date, description, amount, category</p>
        <div className="action-row">
          <input type="file" accept=".csv" onChange={(e) => onFileSelect(e.target.files?.[0] || null)} />
          <button onClick={onUpload}>Upload CSV</button>
        </div>
        {csvFile ? <p className="small-text">Selected file: {csvFile.name}</p> : null}
      </section>

      <section className="card">
        <h2>Run Financial Checkup</h2>
        <div className="action-row">
          <button onClick={onTrainMl}>Train ML Models</button>
          <button onClick={onRunCheckup}>Run Checkup</button>
          <button onClick={onDownloadPdf}>Download PDF Report</button>
        </div>
        {mlMetrics?.available ? (
          <p>
            <strong>ML Metrics:</strong> Accuracy {mlMetrics.metadata?.metrics?.risk_accuracy}, F1{" "}
            {mlMetrics.metadata?.metrics?.risk_f1_macro}, MAE {mlMetrics.metadata?.metrics?.score_mae}
          </p>
        ) : (
          <p>No trained ML model yet. Train once before checkup to enable ML insights.</p>
        )}
        {checkup?.ml_insights ? (
          <p>
            <strong>Latest ML prediction:</strong> score {checkup.ml_insights.score}, risk {checkup.ml_insights.risk_level}, confidence {checkup.ml_insights.confidence}
          </p>
        ) : null}
        {checkup?.goal_projection?.length ? (
          <div className="small-text">
            <strong>Goal Tracking:</strong>
            {checkup.goal_projection.map((g) => (
              <div key={g.title}>
                {g.title}:{" "}
                {g.remaining_amount <= 0
                  ? "Goal achieved"
                  : g.estimated_months === null
                    ? "No surplus available"
                    : `${g.estimated_months} month(s) estimated`}
                {` (Remaining: ${formatINR(g.remaining_amount)})`}
              </div>
            ))}
          </div>
        ) : null}
      </section>
    </>
  );
}
