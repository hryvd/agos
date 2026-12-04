import React from "react";
import { Pause, Play, Radio, Layers, BrainCircuit, Box } from "lucide-react";
import { GridScale, ScenarioId, WEATHER_SCENARIOS } from "../data/batangasCity";

export type AppTab = "twin" | "deeplearning" | "nodestudio";

interface TopBarProps {
  activeTab: AppTab;
  onSelectTab: (tab: AppTab) => void;
  scenarioId: ScenarioId;
  onChangeScenario: (id: ScenarioId) => void;
  gridScale: GridScale;
  onChangeGridScale: (scale: GridScale) => void;
  isPlaying: boolean;
  onTogglePlay: () => void;
}

const TABS: Array<{ id: AppTab; label: string; icon: React.ReactNode }> = [
  { id: "twin", label: "City Twin", icon: <Layers className="w-3.5 h-3.5" /> },
  { id: "deeplearning", label: "Deep Learning", icon: <BrainCircuit className="w-3.5 h-3.5" /> },
  { id: "nodestudio", label: "3D Node Twin", icon: <Box className="w-3.5 h-3.5" /> },
];

const SCALES: GridScale[] = [2, 12, 32];

export const TopBar: React.FC<TopBarProps> = ({
  activeTab,
  onSelectTab,
  scenarioId,
  onChangeScenario,
  gridScale,
  onChangeGridScale,
  isPlaying,
  onTogglePlay,
}) => {
  return (
    <header className="h-14 px-4 lg:px-6 bg-white/90 backdrop-blur-md border-b border-slate-200 flex items-center justify-between gap-3 shrink-0 z-30">
      {/* Brand */}
      <div className="flex items-center gap-2.5 min-w-0">
        <div className="w-8 h-8 rounded-lg bg-teal-700 text-white flex items-center justify-center shadow-xs shrink-0">
          <Radio className="w-4 h-4" />
        </div>
        <div className="leading-tight truncate">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-sm tracking-tight text-slate-900">
              Batangan Grid
            </span>
            <span className="hidden sm:inline-flex items-center px-1.5 py-0.5 text-[10px] font-medium rounded bg-teal-50 text-teal-800 border border-teal-200">
              v3.0
            </span>
          </div>
          <p className="text-[11px] text-slate-500 truncate hidden md:block">
            Batangas City Digital Twin · ST-GNN Attention Engine
          </p>
        </div>
      </div>

      {/* Navigation Tabs */}
      <nav
        aria-label="Primary sections"
        className="flex items-center bg-slate-100 p-1 rounded-lg border border-slate-200/80"
      >
        {TABS.map((tab) => {
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onSelectTab(tab.id)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all cursor-pointer ${
                active
                  ? "bg-white text-slate-900 shadow-xs border border-slate-200/60"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {tab.icon}
              <span>{tab.label}</span>
            </button>
          );
        })}
      </nav>

      {/* Simulation Controls */}
      <div className="flex items-center gap-2 shrink-0">
        <label className="sr-only" htmlFor="scenario-select">
          Weather Scenario
        </label>
        <select
          id="scenario-select"
          value={scenarioId}
          onChange={(e) => onChangeScenario(e.target.value as ScenarioId)}
          className="h-8 pl-2.5 pr-7 text-xs font-medium text-slate-800 bg-white border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-600/20 focus:border-teal-600 cursor-pointer"
        >
          {Object.values(WEATHER_SCENARIOS).map((s) => (
            <option key={s.id} value={s.id}>
              {s.shortLabel}
            </option>
          ))}
        </select>

        {/* Grid Density Multiplier */}
        <div
          className="hidden sm:flex items-center bg-slate-100 p-0.5 rounded-lg border border-slate-200/80"
          title="Simulated Deployed Node Density Across Batangas City"
        >
          {SCALES.map((s) => {
            const active = gridScale === s;
            return (
              <button
                key={s}
                type="button"
                onClick={() => onChangeGridScale(s)}
                className={`px-2.5 py-1 rounded-md text-[11px] font-medium font-mono-num transition-all cursor-pointer ${
                  active
                    ? "bg-slate-900 text-white shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {s} Nodes
              </button>
            );
          })}
        </div>

        <button
          type="button"
          onClick={onTogglePlay}
          className={`h-8 px-2.5 rounded-lg text-xs font-medium flex items-center gap-1.5 border transition-colors cursor-pointer ${
            isPlaying
              ? "bg-teal-700 text-white border-teal-700 hover:bg-teal-800"
              : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
          }`}
          title={isPlaying ? "Pause timeline progression" : "Play timeline progression"}
        >
          {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
          <span className="hidden lg:inline">{isPlaying ? "Live" : "Play"}</span>
        </button>
      </div>
    </header>
  );
};
