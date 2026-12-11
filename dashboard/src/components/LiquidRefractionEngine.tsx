import React, { useEffect, useRef } from "react";

const SVG_NS = "http://www.w3.org/2000/svg";

/**
 * Generates an offscreen SDF rim-refraction displacement texture for a rounded rectangle:
 * - Interior pixels stay neutral (128, 128, 128) so text/icons remain razor sharp.
 * - Perimeter rim (`rimWidth`) curves light quadratically inward toward edges.
 */
function buildEdgeRefractionMap(width: number, height: number, radius: number): string {
  const scale = Math.min(1, 256 / Math.max(width, height));
  const w = Math.max(8, Math.round(width * scale));
  const h = Math.max(8, Math.round(height * scale));
  const r = Math.max(0, Math.min(radius * scale, w * 0.5, h * 0.5));
  const rimWidth = Math.max(2, Math.min(18 * scale, w / 3.5, h / 3.5));

  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  if (!ctx) return "";

  const img = ctx.createImageData(w, h);
  const data = img.data;
  const cx = w * 0.5;
  const cy = h * 0.5;
  const bx = w * 0.5 - r;
  const by = h * 0.5 - r;

  for (let y = 0; y < h; y++) {
    const dy = Math.abs(y + 0.5 - cy) - by;
    const qy = Math.max(dy, 0);
    for (let x = 0; x < w; x++) {
      const dx = Math.abs(x + 0.5 - cx) - bx;
      const qx = Math.max(dx, 0);
      const sd = Math.hypot(qx, qy) + Math.min(Math.max(dx, dy), 0) - r;
      const inwardDist = -sd;

      const idx = (y * w + x) * 4;
      if (inwardDist <= 0 || inwardDist >= rimWidth) {
        data[idx] = 128;
        data[idx + 1] = 128;
        data[idx + 2] = 128;
        data[idx + 3] = 255;
      } else {
        // Compute inward normal vector
        let nx = 0;
        let ny = 0;
        if (qx > 0 || qy > 0) {
          const len = Math.max(1e-4, Math.hypot(qx, qy));
          nx = (x + 0.5 < cx ? 1 : -1) * (qx / len);
          ny = (y + 0.5 < cy ? 1 : -1) * (qy / len);
        } else if (dx > dy) {
          nx = x + 0.5 < cx ? 1 : -1;
        } else {
          ny = y + 0.5 < cy ? 1 : -1;
        }
        const mag = Math.pow(1 - inwardDist / rimWidth, 2) * 110;
        data[idx] = Math.max(0, Math.min(255, Math.round(128 + nx * mag)));
        data[idx + 1] = Math.max(0, Math.min(255, Math.round(128 + ny * mag)));
        data[idx + 2] = 128;
        data[idx + 3] = 255;
      }
    }
  }

  ctx.putImageData(img, 0, 0);
  return canvas.toDataURL("image/png");
}

export const LiquidRefractionEngine: React.FC = () => {
  const defsRef = useRef<SVGDefsElement | null>(null);

  useEffect(() => {
    const defs = defsRef.current;
    if (!defs) return;

    const reduceTransparency =
      window.matchMedia?.("(prefers-reduced-transparency: reduce)").matches ?? false;
    const supportsSvgBackdrop =
      typeof CSS !== "undefined" &&
      CSS.supports?.("backdrop-filter", 'url("#lens-test")');

    if (reduceTransparency || !supportsSvgBackdrop) return;

    const filterCache = new Map<string, string>();
    const observedEls = new WeakSet<Element>();
    let rafPending = false;

    const ensureFilter = (w: number, h: number, r: number): string => {
      const qw = Math.max(16, Math.round(w / 4) * 4);
      const qh = Math.max(16, Math.round(h / 4) * 4);
      const qr = Math.max(0, Math.round(r / 4) * 4);
      const key = `${qw}-${qh}-${qr}`;
      const cached = filterCache.get(key);
      if (cached) return cached;

      const filterId = `lens-${key}`;
      const dataUrl = buildEdgeRefractionMap(qw, qh, qr);
      if (!dataUrl) return "";

      const filterEl = document.createElementNS(SVG_NS, "filter");
      filterEl.setAttribute("id", filterId);
      filterEl.setAttribute("x", "0%");
      filterEl.setAttribute("y", "0%");
      filterEl.setAttribute("width", "100%");
      filterEl.setAttribute("height", "100%");
      filterEl.setAttribute("color-interpolation-filters", "sRGB");

      const feImg = document.createElementNS(SVG_NS, "feImage");
      feImg.setAttribute("x", "0%");
      feImg.setAttribute("y", "0%");
      feImg.setAttribute("width", "100%");
      feImg.setAttribute("height", "100%");
      feImg.setAttribute("href", dataUrl);
      feImg.setAttribute("result", "map");
      feImg.setAttribute("preserveAspectRatio", "none");

      const feDisp = document.createElementNS(SVG_NS, "feDisplacementMap");
      feDisp.setAttribute("in", "SourceGraphic");
      feDisp.setAttribute("in2", "map");
      feDisp.setAttribute("scale", "28");
      feDisp.setAttribute("xChannelSelector", "R");
      feDisp.setAttribute("yChannelSelector", "G");

      filterEl.appendChild(feImg);
      filterEl.appendChild(feDisp);
      defs.appendChild(filterEl);

      filterCache.set(key, filterId);
      return filterId;
    };

    const syncAllLenses = () => {
      rafPending = false;
      const nodes = document.querySelectorAll<HTMLElement>(".liquid-lens, .liquid-lens--subtle");
      nodes.forEach((el) => {
        if (!observedEls.has(el)) {
          observedEls.add(el);
          ro.observe(el);
        }
        const rect = el.getBoundingClientRect();
        if (rect.width < 12 || rect.height < 12) return;
        const brRaw = parseFloat(window.getComputedStyle(el).borderTopLeftRadius || "12") || 12;
        const fid = ensureFilter(rect.width, rect.height, brRaw);
        if (fid) {
          const nextVal = `url("#${fid}") blur(2px)`;
          if (el.style.getPropertyValue("--liquid-backdrop") !== nextVal) {
            el.style.setProperty("--liquid-backdrop", nextVal);
          }
        }
      });
    };

    const scheduleSync = () => {
      if (rafPending) return;
      rafPending = true;
      requestAnimationFrame(syncAllLenses);
    };

    const ro = new ResizeObserver(scheduleSync);
    const mo = new MutationObserver(scheduleSync);
    mo.observe(document.body, { childList: true, subtree: true });
    scheduleSync();

    return () => {
      mo.disconnect();
      ro.disconnect();
    };
  }, []);

  return (
    <svg
      aria-hidden="true"
      width="0"
      height="0"
      style={{ position: "fixed", width: 0, height: 0, pointerEvents: "none" }}
    >
      <defs ref={defsRef} />
    </svg>
  );
};
