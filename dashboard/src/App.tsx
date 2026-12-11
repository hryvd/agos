import React, { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Box,
  Clock,
  Droplets,
  Flame,
  Map as MapIcon,
  Network,
  Wind,
} from "lucide-react";
import {
  BARANGAY_BY_ID,
  CITY_NODES,
  GridScale,
  NodeKind,
  ScenarioId,
  WEATHER_SCENARIOS,
} from "./data/batangasCity";
import { computeSimulationState } from "./engine/simulation";
import { AppTab, TopBar } from "./components/TopBar";
import { CityDigitalTwin3D } from "./components/CityDigitalTwin3D";
import { BatangasMap2D } from "./components/BatangasMap2D";
import { NodeInspectorDrawer } from "./components/NodeInspectorDrawer";
import { DeepLearningView } from "./components/DeepLearningView";
import { NodeTwinStudio } from "./components/NodeTwinStudio";
import { LiquidRefractionEngine } from "./components/LiquidRefractionEngine";

export function App() {
  const [activeTab, setActiveTab] = useState<AppTab>("twin");
  const [mapDimension, setMapDimension] = useState<"3d" | "2d">("3d");
  const [scenarioId, setScenarioId] = useState<ScenarioId>("habagat");
  const [gridScale, setGridScale] = useState<GridScale>(32);
  const [hourOffset, setHourOffset] = useState<number>(2.4);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);

  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [focusTarget, setFocusTarget] = useState<{
    x: number;
    z: number;
    key: number;
  } | null>(null);
  const [studioKind, setStudioKind] = useState<NodeKind>("bundok");

  // Telemetry & geometry overlays
  const [showModels, setShowModels] = useState(true);
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [showFlood, setShowFlood] = useState(true);
  const [showWindFlow, setShowWindFlow] = useState(true);
  const [showMeshLinks, setShowMeshLinks] = useState(true);

  useEffect(() => {
    if (!isPlaying) return;
    const id = window.setInterval(() => {
      setHourOffset((prev) => {
        const next = prev + 0.08;
        return next > 6.0 ? 0.0 : Number(next.toFixed(2));
      });
    }, 120);
    return () => window.clearInterval(id);
  }, [isPlaying]);

  const sim = useMemo(
    () => computeSimulationState(scenarioId, gridScale, hourOffset),
    [scenarioId, gridScale, hourOffset],
  );

  const selectedNode = useMemo(
    () => sim.activeNodes.find((n) => n.spec.id === selectedNodeId) ?? null,
    [sim.activeNodes, selectedNodeId],
  );

  const handleSelectNode = (nodeId: string) => {
    setSelectedNodeId(nodeId);
    const spec = CITY_NODES.find((n) => n.id === nodeId);
    if (spec) {
      setFocusTarget({ x: spec.x, z: spec.z, key: Date.now() });
    }
  };

  const handleFocusBarangay = (barangayId: string) => {
    const zone = BARANGAY_BY_ID[barangayId];
    if (!zone) return;
    setFocusTarget({ x: zone.x, z: zone.z, key: Date.now() });
  };

  const handleInspectBarangayFromDL = (barangayId: string) => {
    setActiveTab("twin");
    setSelectedNodeId(null);
    handleFocusBarangay(barangayId);
  };

  const handleOpenStudioForKind = (kind: NodeKind) => {
    setStudioKind(kind);
    setActiveTab("nodestudio");
  };

  const handleScenarioChange = (id: ScenarioId) => {
    setScenarioId(id);
    if (id === "flashcell") setHourOffset(1.4);
    else if (id === "typhoon") setHourOffset(3.0);
    else if (id === "habagat") setHourOffset(2.4);
    else setHourOffset(1.0);
  };

  const scenarioMeta = WEATHER_SCENARIOS[scenarioId];

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-black text-[#f4f4f6]">
      <LiquidRefractionEngine />

      <TopBar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        scenarioId={scenarioId}
        onChangeScenario={handleScenarioChange}
        gridScale={gridScale}
        onChangeGridScale={setGridScale}
        isPlaying={isPlaying}
        onTogglePlay={() => setIsPlaying((p) => !p)}
      />

      {activeTab === "twin" && (
        <div className="flex-1 flex flex-col lg:flex-row overflow-hidden">
          {/* Primary Obsidian 3D / 2D Canvas */}
          <div className="relative flex-1 overflow-hidden bg-black">
            {mapDimension === "3d" ? (
              <CityDigitalTwin3D
                sim={sim}
                selectedNodeId={selectedNode?.spec.id ?? null}
                focusTarget={focusTarget}
                onSelectNode={handleSelectNode}
                showModels={showModels}
                showHeatmap={showHeatmap}
                showFlood={showFlood}
                showWindFlow={showWindFlow}
                showMeshLinks={showMeshLinks}
              />
            ) : (
              <BatangasMap2D
                sim={sim}
                selectedNodeId={selectedNode?.spec.id ?? null}
                onSelectNode={handleSelectNode}
                onFocusBarangay={handleFocusBarangay}
                showHeatmap={showHeatmap}
                showMeshLinks={showMeshLinks}
                showWindFlow={showWindFlow}
              />
            )}

            {/* Floating Optical-Glass KPI Pills */}
            <div className="pointer-events-none absolute top-3 left-3 right-3 flex flex-wrap items-start justify-between gap-2 z-20">
              <div className="pointer-events-auto flex flex-wrap items-center gap-2 hero-rise">
                <KpiPill
                  icon={<Network className="w-3.5 h-3.5 text-[#629e68]" />}
                  label="GRID ACTIVE"
                  value={`${sim.totalBundokCount + sim.totalKapataganCount} Nodes`}
                  sub={`${sim.totalBundokCount}B · ${sim.totalKapataganCount}K`}
                />
                <KpiPill
                  icon={<Clock className="w-3.5 h-3.5 text-[#f4f4f6]" />}
                  label="LEAD TIME"
                  value={`+${sim.gridScaleSummary.leadTimeMin} min`}
                  sub={`${sim.gridScaleSummary.coveragePct}% area`}
                />
                <KpiPill
                  icon={
                    <AlertTriangle
                      className={`w-3.5 h-3.5 ${
                        sim.criticalCount > 0 ? "text-[#FF4014]" : "text-[#8a8a93]"
                      }`}
                    />
                  }
                  label="ATTENTION"
                  value={`${sim.attentionCount} Brgys`}
                  sub={`${sim.criticalCount} critical`}
                  accent={sim.criticalCount > 0}
                />
                <KpiPill
                  icon={<Activity className="w-3.5 h-3.5 text-[#f4f4f6]" />}
                  label="ST-GNN CONF"
                  value={`${sim.gridScaleSummary.confidencePct}%`}
                  sub={`±${sim.gridScaleSummary.floodRmseM.toFixed(2)}m`}
                />
              </div>

              {/* 3D <-> 2D Viewport Switch */}
              <div className="pointer-events-auto liquid-lens flex items-center p-1 rounded-xl gap-0.5">
                <button
                  type="button"
                  onClick={() => setMapDimension("3d")}
                  className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg font-mono-num text-[10px] uppercase tracking-wider cursor-pointer transition-colors ${
                    mapDimension === "3d"
                      ? "bg-white/[0.10] text-[#f4f4f6]"
                      : "text-[#8a8a93] hover:text-[#f4f4f6]"
                  }`}
                >
                  <Box className={`w-3 h-3 ${mapDimension === "3d" ? "text-[#FF4014]" : ""}`} />
                  <span>3D Twin</span>
                </button>
                <button
                  type="button"
                  onClick={() => setMapDimension("2d")}
                  className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg font-mono-num text-[10px] uppercase tracking-wider cursor-pointer transition-colors ${
                    mapDimension === "2d"
                      ? "bg-white/[0.10] text-[#f4f4f6]"
                      : "text-[#8a8a93] hover:text-[#f4f4f6]"
                  }`}
                >
                  <MapIcon className={`w-3 h-3 ${mapDimension === "2d" ? "text-[#FF4014]" : ""}`} />
                  <span>2D Map</span>
                </button>
              </div>
            </div>

            {/* Bottom Floating Layer Toggles + Storm Horizon Scrubber */}
            <div className="pointer-events-none absolute bottom-3 left-3 right-3 flex flex-wrap items-end justify-between gap-2.5 z-20">
              <div className="pointer-events-auto liquid-lens flex flex-wrap items-center gap-1 p-1.5 rounded-xl">
                {mapDimension === "3d" && (
                  <LayerButton
                    active={showModels}
                    onClick={() => setShowModels((v) => !v)}
                    icon={<Box className="w-3 h-3" />}
                    label="3D Models"
                  />
                )}
                <LayerButton
                  active={showHeatmap}
                  onClick={() => setShowHeatmap((v) => !v)}
                  icon={<Flame className="w-3 h-3" />}
                  label="AI Heatmap"
                />
                {mapDimension === "3d" && (
                  <LayerButton
                    active={showFlood}
                    onClick={() => setShowFlood((v) => !v)}
                    icon={<Droplets className="w-3 h-3" />}
                    label="Flood Surge"
                  />
                )}
                <LayerButton
                  active={showWindFlow}
                  onClick={() => setShowWindFlow((v) => !v)}
                  icon={<Wind className="w-3 h-3" />}
                  label="Wind Flow"
                />
                <LayerButton
                  active={showMeshLinks}
                  onClick={() => setShowMeshLinks((v) => !v)}
                  icon={<Network className="w-3 h-3" />}
                  label="Mesh Links"
                />
              </div>

              {/* Time Horizon Scrubber */}
              <div className="pointer-events-auto liquid-lens frame-cross px-3.5 py-2 rounded-xl flex items-center gap-3 min-w-[270px]">
                <div className="leading-none">
                  <div className="micro-label text-[9px] text-[#8a8a93]">
                    {scenarioMeta.shortLabel}
                  </div>
                  <div className="text-xs font-semibold text-[#f4f4f6] font-mono-num mt-1">
                    T+{hourOffset.toFixed(1)}h
                  </div>
                </div>
                <input
                  type="range"
                  aria-label="Simulation timeline hour"
                  className="flex-1 clean-range"
                  min={0}
                  max={6}
                  step={0.1}
                  value={hourOffset}
                  onChange={(e) => setHourOffset(parseFloat(e.target.value))}
                />
                <span
                  className={`text-[11px] font-mono-num ${
                    sim.peakRainMmH >= 30 ? "text-[#FF4014] font-semibold" : "text-[#8a8a93]"
                  }`}
                >
                  {sim.peakRainMmH} mm/h
                </span>
              </div>
            </div>
          </div>

          <NodeInspectorDrawer
            sim={sim}
            selectedNode={selectedNode}
            onClearSelection={() => setSelectedNodeId(null)}
            onSelectBarangay={handleFocusBarangay}
            onSelectNode={handleSelectNode}
            onOpenFull3DStudio={handleOpenStudioForKind}
          />
        </div>
      )}

      {activeTab === "deeplearning" && (
        <DeepLearningView
          sim={sim}
          onChangeGridScale={setGridScale}
          onInspectBarangayIn3D={handleInspectBarangayFromDL}
        />
      )}

      {activeTab === "nodestudio" && (
        <NodeTwinStudio
          sim={sim}
          kind={studioKind}
          onChangeKind={setStudioKind}
        />
      )}
    </div>
  );
}

const KpiPill: React.FC<{
  icon: React.ReactNode;
  label: string;
  value: string;
  sub: string;
  accent?: boolean;
}> = ({ icon, label, value, sub, accent }) => (
  <div className="liquid-lens frame-cross px-3 py-1.5 rounded-xl flex items-center gap-2.5">
    <div className="p-1.5 rounded-lg bg-white/[0.04]">{icon}</div>
    <div className="leading-tight">
      <div className="micro-label text-[9px] text-[#8a8a93]">{label}</div>
      <div className="flex items-baseline gap-1.5 mt-0.5">
        <span className="font-display text-xs font-semibold text-[#f4f4f6]">
          {value}
        </span>
        <span
          className={`text-[10px] font-mono-num hidden sm:inline ${
            accent ? "text-[#FF4014]" : "text-[#8a8a93]"
          }`}
        >
          {sub}
        </span>
      </div>
    </div>
  </div>
);

const LayerButton: React.FC<{
  active: boolean;
  onClick: () => void;
  icon: React.ReactNode;
  label: string;
}> = ({ active, onClick, icon, label }) => (
  <button
    type="button"
    onClick={onClick}
    className={`px-2.5 py-1 rounded-lg font-mono-num text-[10px] uppercase tracking-wider flex items-center gap-1.5 transition-colors cursor-pointer ${
      active
        ? "bg-white/[0.09] text-[#f4f4f6]"
        : "text-[#8a8a93] hover:text-[#f4f4f6]"
    }`}
  >
    <span className={active ? "text-[#FF4014]" : "text-[#5c5c64]"}>{icon}</span>
    <span>{label}</span>
  </button>
);

export default App;
