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

  // Clean map overlay toggles
  const [showModels, setShowModels] = useState(true);
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [showFlood, setShowFlood] = useState(true);
  const [showWindFlow, setShowWindFlow] = useState(true);
  const [showMeshLinks, setShowMeshLinks] = useState(true);

  // Smooth playback loop across 0..6h storm horizon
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

  // Clear selected node if user scales down to 2 or 12 nodes and it disappears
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
    // Jump flashcell slightly earlier so the upland burst & lead-time advantage shine immediately
    if (id === "flashcell") setHourOffset(1.4);
    else if (id === "typhoon") setHourOffset(3.0);
    else if (id === "habagat") setHourOffset(2.4);
    else setHourOffset(1.0);
  };

  const scenarioMeta = WEATHER_SCENARIOS[scenarioId];

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-[#F4F6F9] text-slate-900">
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
          {/* Primary Map / 3D Digital Twin Canvas */}
          <div className="relative flex-1 overflow-hidden">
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

            {/* Floating Top KPI Bar (Compact, Breathable) */}
            <div className="pointer-events-none absolute top-3 left-3 right-3 flex flex-wrap items-start justify-between gap-2 z-20">
              <div className="pointer-events-auto flex flex-wrap items-center gap-2">
                <KpiPill
                  icon={<Network className="w-3.5 h-3.5 text-teal-700" />}
                  label="Grid Active"
                  value={`${sim.totalBundokCount + sim.totalKapataganCount} Nodes`}
                  sub={`${sim.totalBundokCount}B · ${sim.totalKapataganCount}K`}
                />
                <KpiPill
                  icon={<Clock className="w-3.5 h-3.5 text-blue-600" />}
                  label="Lead Time"
                  value={`+${sim.gridScaleSummary.leadTimeMin} min`}
                  sub={`${sim.gridScaleSummary.coveragePct}% area`}
                />
                <KpiPill
                  icon={
                    <AlertTriangle
                      className={`w-3.5 h-3.5 ${
                        sim.criticalCount > 0 ? "text-rose-600" : "text-amber-600"
                      }`}
                    />
                  }
                  label="Attention"
                  value={`${sim.attentionCount} Brgys`}
                  sub={`${sim.criticalCount} critical`}
                />
                <KpiPill
                  icon={<Activity className="w-3.5 h-3.5 text-slate-700" />}
                  label="ST-GNN Conf"
                  value={`${sim.gridScaleSummary.confidencePct}%`}
                  sub={`±${sim.gridScaleSummary.floodRmseM.toFixed(2)}m`}
                />
              </div>

              {/* 3D <-> 2D Switch */}
              <div className="pointer-events-auto flex items-center bg-white/92 backdrop-blur-md p-1 rounded-xl border border-slate-200 shadow-xs">
                <button
                  type="button"
                  onClick={() => setMapDimension("3d")}
                  className={`flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium cursor-pointer transition-colors ${
                    mapDimension === "3d"
                      ? "bg-slate-900 text-white"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  <Box className="w-3.5 h-3.5" />
                  <span>3D Twin</span>
                </button>
                <button
                  type="button"
                  onClick={() => setMapDimension("2d")}
                  className={`flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium cursor-pointer transition-colors ${
                    mapDimension === "2d"
                      ? "bg-slate-900 text-white"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  <MapIcon className="w-3.5 h-3.5" />
                  <span>2D Map</span>
                </button>
              </div>
            </div>

            {/* Bottom Floating Layer Toggles + Storm Horizon Scrubber */}
            <div className="pointer-events-none absolute bottom-3 left-3 right-3 flex flex-wrap items-end justify-between gap-2.5 z-20">
              {/* Layer Pills */}
              <div className="pointer-events-auto flex flex-wrap items-center gap-1.5 bg-white/92 backdrop-blur-md p-1.5 rounded-xl border border-slate-200 shadow-xs">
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

              {/* Clean Time Horizon Slider */}
              <div className="pointer-events-auto bg-white/92 backdrop-blur-md px-3.5 py-2 rounded-xl border border-slate-200 shadow-xs flex items-center gap-3 min-w-[260px]">
                <div className="leading-none">
                  <div className="text-[10px] font-medium text-slate-500">
                    {scenarioMeta.shortLabel}
                  </div>
                  <div className="text-xs font-semibold text-slate-900 font-mono-num mt-0.5">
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
                <span className="text-[11px] font-mono-num text-slate-500">
                  {sim.peakRainMmH} mm/h
                </span>
              </div>
            </div>
          </div>

          {/* Right Inspection Drawer */}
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
}> = ({ icon, label, value, sub }) => (
  <div className="bg-white/92 backdrop-blur-md px-3 py-1.5 rounded-xl border border-slate-200 shadow-xs flex items-center gap-2">
    <div className="p-1.5 rounded-lg bg-slate-50 border border-slate-100">{icon}</div>
    <div className="leading-tight">
      <div className="text-[10px] text-slate-500 font-medium">{label}</div>
      <div className="flex items-baseline gap-1.5">
        <span className="text-xs font-semibold text-slate-900 font-mono-num">
          {value}
        </span>
        <span className="text-[10px] text-slate-500 font-mono-num hidden sm:inline">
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
    className={`px-2.5 py-1 rounded-lg text-[11px] font-medium flex items-center gap-1 transition-colors cursor-pointer ${
      active
        ? "bg-teal-700 text-white"
        : "bg-slate-100/80 text-slate-600 hover:text-slate-900"
    }`}
  >
    {icon}
    <span>{label}</span>
  </button>
);

export default App;
