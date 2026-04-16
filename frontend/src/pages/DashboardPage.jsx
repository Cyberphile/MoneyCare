import React from "react";
import { AnalyticsDashboard } from "../components/AnalyticsDashboard";
import { GoalStrategyRecommendations } from "../components/GoalStrategyRecommendations";
import { HistoryChart } from "../components/HistoryChart";
import { Recommendations } from "../components/Recommendations";
import { ScoreCard } from "../components/ScoreCard";

export function DashboardPage({ checkup, analytics, history }) {
  if (!checkup?.report) {
    return (
      <section className="card">
        <h2>Dashboard</h2>
        <p>Run a financial checkup from the Setup page to unlock scorecards, analytics, and goal-based strategies.</p>
      </section>
    );
  }

  return (
    <>
      <ScoreCard checkup={checkup} />
      <Recommendations items={checkup?.report?.recommendations} />
      <GoalStrategyRecommendations items={checkup?.goal_based_recommendations} />
      <AnalyticsDashboard analytics={analytics} />
      <HistoryChart reports={history} />
    </>
  );
}
