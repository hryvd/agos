import React from "react";
import { Pause, Play, Layers, BrainCircuit, Box } from "lucide-react";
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

const TABS: Array<{ id: AppTab; code: string; label: string; icon: React.ReactNode }> = [
  { id: "twin", code: "01", label: "CITY TWIN", icon: <Layers className="w-3.5 h-3.5" /> },
  { id: "deeplearning", code: "02", label: "DEEP LEARNING", icon: <BrainCircuit className="w-3.5 h-3.5" /> },
  { id: "nodestudio", code: "03", label: "3D NODE TWIN", icon: <Box className="w-3.5 h-3.5" /> },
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
    <header className="h-14 px-4 lg:px-6 bg-black/85 backdrop-blur-md border-b border-white/[0.06] flex items-center justify-between gap-3 shrink-0 z-30">
      {/* Chrome Wordmark Brand */}
      <div className="flex items-center gap-3 min-w-0">
        <div className="flex items-center gap-2 shrink-0">
          <span className="w-2 h-2 rounded-full bg-[#FF4014] shadow-[0_0_8px_rgba(255,64,20,0.75)]" />
          <span className="chrome-wordmark font-bold text-sm sm:text-base tracking-wide uppercase">
            BATANGAN GRID
          </span>
        </div>
        <div className="hidden md:flex items-center gap-2 font-mono-num text-[10px] tracking-[0.14em] uppercase text-[#5c5c64] truncate">
          <span>V3.0</span>
          <span>//</span>
          <span className="text-[#8a8a93]">13.7565°N 121.0583°E</span>
        </div>
      </div>

      {/* Numbered Micro-Mono Navigation Tabs */}
      <nav
        aria-label="Primary sections"
        className="liquid-lens--subtle flex items-center p-1 rounded-xl gap-0.5"
      >
        {TABS.map((tab) => {
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onSelectTab(tab.id)}
              className={`relative flex items-center gap-1.5 px-3 py-1.5 rounded-lg font-mono-num text-[10px] sm:text-[11px] uppercase tracking-[0.12em] transition-all cursor-pointer ${
                active
                  ? "bg-white/[0.08] text-[#f4f4f6]"
                  : "text-[#8a8a93] hover:text-[#f4f4f6]"
              }`}
            >
              <span className={active ? "text-[#FF4014]" : "text-[#5c5c64]"}>{tab.code}</span>
              <span className="hidden sm:inline">{tab.icon}</span>
              <span>{tab.label}</span>
              {active && (
                <span className="absolute bottom-0 left-3 right-3 h-[1.5px] bg-[#FF4014] rounded-full" />
              )}
            </button>
          );
        })}
      </nav>

      {/* Scenario, Grid Scale & Timeline Transport */}
      <div className="flex items-center gap-2 shrink-0">
        <label className="sr-only" htmlFor="scenario-select">
          Weather Scenario
        </label>
        <select
          id="scenario-select"
          value={scenarioId}
          onChange={(e) => onChangeScenario(e.target.value as ScenarioId)}
          className="h-8 pl-2.5 pr-6 font-mono-num text-[11px] text-[#f4f4f6] bg-[#070709] border border-white/[0.08] rounded-lg focus:outline-none focus:border-[#FF4014]/60 cursor-pointer"
        >
          {Object.values(WEATHER_SCENARIOS).map((s) => (
            <option key={s.id} value={s.id} className="bg-[#070709] text-[#f4f4f6]">
              {s.shortLabel}
            </option>
          ))}
        </select>

        {/* Grid Density Multiplier */}
        <div
          className="liquid-lens--subtle hidden sm:flex items-center p-0.5 rounded-lg"
          title="Simulated Deployed Node Density Across Batangas City"
        >
          {SCALES.map((s) => {
            const active = gridScale === s;
            return (
              <button
                key={s}
                type="button"
                onClick={() => onChangeGridScale(s)}
                className={`px-2.5 py-1 rounded-md text-[10px] font-medium font-mono-num uppercase tracking-wider transition-all cursor-pointer ${
                  active
                    ? "bg-white/[0.10] text-[#f4f4f6]"
                    : "text-[#8a8a93] hover:text-[#f4f4f6]"
                }`}
              >
                <span className={active ? "text-[#FF4014] mr-1" : "hidden"}>·</span>
                {s}N
              </button>
            );
          })}
        </div>

        <button
          type="button"
          onClick={onTogglePlay}
          className={`liquid-lens--subtle liquid-lens--interactive h-8 px-3 rounded-lg font-mono-num text-[10px] uppercase tracking-[0.14em] flex items-center gap-1.5 ${
            isPlaying ? "frame-cross text-[#f4f4f6]" : "text-[#8a8a93] hover:text-[#f4f4f6]"
          }`}
          title={isPlaying ? "Pause timeline progression" : "Play timeline progression"}
        >
          {isPlaying ? (
            <>
              <span className="w-1.5 h-1.5 rounded-full bg-[#FF4014] animate-pulse" />
              <Pause className="w-3 h-3 text-[#f4f4f6]" />
              <span className="hidden lg:inline">LIVE</span>
            </>
          ) : (
            <>
              <Play className="w-3 h-3 text-[#FF4014]" />
              <span className="hidden lg:inline">PLAY</span>
            </>
          )}
        </button>
      </div>
    </header>
  );
};
