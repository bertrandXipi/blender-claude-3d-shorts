import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import hudH from '../public/hud_h.json';
import hudV from '../public/hud_v.json';
import hudC from '../public/hud_c.json';

// Surcouche « vision de l'IA » : positions écran exportées de Blender (scripts/export_hud.py)
const GREEN = '#06f274';
const NAVY = '#141a4a';
const RED = '#ff5a4e';
const MONO = 'JetBrains Mono';

type Jar = {id: string; b: [number, number, number, number]; ok: boolean};
export type HudData = {frames: {cam: string; jars: Jar[]}[]; produits: Record<string, {nom: string; prix: string}>};

// Importé dans le bundle (pas de fetch : le serveur local saturait sous charge)
const HUDS = {h: hudH, v: hudV, c: hudC} as unknown as Record<string, HudData>;
export const useHud = (format: string): HudData | null => HUDS[format] ?? null;

// Image où chaque bocal devient lisible (pour faire apparaître sa fiche puis l'estomper)
const firstOk = (d: HudData) => {
  const m: Record<string, number> = {};
  d.frames.forEach((f, i) => f.jars.forEach((j) => {
    if (j.ok && m[j.id] === undefined) m[j.id] = i + 1;
  }));
  return m;
};

const Brackets: React.FC<{color: string; w: number; h: number; t: number}> = ({color, w, h, t}) => {
  const L = Math.max(8, Math.min(w, h) * 0.28);
  const c = (s: React.CSSProperties) => <div style={{position: 'absolute', width: L, height: L, borderColor: color, borderStyle: 'solid', borderWidth: 0, ...s}} />;
  return (
    <>
      {c({left: 0, top: 0, borderLeftWidth: t, borderTopWidth: t})}
      {c({right: 0, top: 0, borderRightWidth: t, borderTopWidth: t})}
      {c({left: 0, bottom: 0, borderLeftWidth: t, borderBottomWidth: t})}
      {c({right: 0, bottom: 0, borderRightWidth: t, borderBottomWidth: t})}
    </>
  );
};

const SHOTS = ['Plan2_large', 'Plan4_rangement', 'Plan5_robot'];

export const Hud: React.FC<{data: HudData; v: boolean; k?: number}> = ({data, v, k = 1}) => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const fr = data.frames[Math.min(frame, data.frames.length - 1)];
  if (!fr || !SHOTS.includes(fr.cam)) return null;
  const okAt = firstOk(data);
  const s = (v ? 1 : 0.85) * k;
  const shotStart = data.frames.findIndex((f) => f.cam === fr.cam);
  const fadeIn = interpolate(frame - shotStart, [0, 8], [0, 1], {extrapolateRight: 'clamp'});
  const gift = fr.cam === 'Plan5_robot';
  const scanY = ((frame - shotStart) * 22) % (height * 1.3);
  return (
    <AbsoluteFill style={{opacity: fadeIn}}>
      {!gift && <div style={{position: 'absolute', left: 0, right: 0, top: scanY - 60, height: 60, background: `linear-gradient(to bottom, transparent, ${GREEN}33)`, borderBottom: `1px solid ${GREEN}88`}} />}
      {fr.jars.filter((j) => (gift ? j.id === 'Bocal_cadeau' : j.id !== 'Bocal_cadeau')).map((j) => {
        const [x0, y0, x1, y1] = j.b;
        const pad = 6 * s;
        const left = x0 * width - pad, top = y0 * height - pad;
        const w = (x1 - x0) * width + 2 * pad, h = (y1 - y0) * height + 2 * pad;
        const since = okAt[j.id] !== undefined ? frame - okAt[j.id] : -1;
        const showInfo = gift && x0 > 0.06 && x1 < 0.94 && y0 > 0.06; // pas d'étiquette coupée au bord
        const info = data.produits[j.id];
        const col = j.ok ? GREEN : RED;
        const flash = j.ok && since >= 0 && since < 6 ? 1 + (6 - since) * 0.04 : 1;
        return (
          <div key={j.id} style={{position: 'absolute', left, top, width: w, height: h, transform: `scale(${flash})`}}>
            <Brackets color={col} w={w} h={h} t={Math.max(2, 3 * s)} />
            {!j.ok && (
              <div style={{position: 'absolute', left: '50%', top: -30 * s, transform: 'translateX(-50%)', fontFamily: MONO, fontWeight: 700, fontSize: 18 * s, color: '#fff', background: RED, borderRadius: 6, padding: `${2 * s}px ${8 * s}px`, whiteSpace: 'nowrap'}}>?</div>
            )}
            {showInfo && (
              <div style={{position: 'absolute', left: '50%', top: -44 * s, transform: 'translateX(-50%)', fontFamily: MONO, fontWeight: 600, fontSize: (gift ? 26 : 17) * s, color: NAVY, background: GREEN, borderRadius: 8, padding: `${4 * s}px ${10 * s}px`, whiteSpace: 'nowrap', opacity: gift ? 1 : interpolate(since, [30, 40], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>
                {info.nom} · {info.prix} €{gift ? ' · en stock' : ''}
              </div>
            )}
          </div>
        );
      })}
      {!gift && <Feed data={data} okAt={okAt} frame={frame} v={v} s={s} />}
    </AbsoluteFill>
  );
};

// Journal des produits reconnus (évite les étiquettes qui se chevauchent en plan large)
const Feed: React.FC<{data: HudData; okAt: Record<string, number>; frame: number; v: boolean; s: number}> = ({data, okAt, frame, v, s}) => {
  const done = Object.entries(okAt).filter(([id, f]) => id !== 'Bocal_cadeau' && f <= frame).sort((a, b) => a[1] - b[1]);
  if (!done.length) return null;
  const rows = done.slice(-5);
  return (
    <div style={{position: 'absolute', ...(v ? {left: 60, right: 60, bottom: 110} : {left: 56, top: 170, width: 470}),
      background: 'rgba(20,26,74,.86)', borderRadius: 18 * s, padding: `${18 * s}px ${22 * s}px`, fontFamily: MONO, color: '#fff',
      boxShadow: '0 16px 40px rgba(0,0,0,.25)'}}>
      <div style={{fontSize: 16 * s, letterSpacing: '0.12em', color: GREEN, marginBottom: 10 * s}}>AGENT IA · FICHES LUES</div>
      {rows.map(([id, f]) => {
        const p = interpolate(frame - f, [0, 6], [0, 1], {extrapolateRight: 'clamp'});
        const info = data.produits[id];
        return (
          <div key={id} style={{display: 'flex', justifyContent: 'space-between', gap: 16, fontSize: 22 * s, lineHeight: 1.55, opacity: p, transform: `translateX(${(1 - p) * -20}px)`}}>
            <span><span style={{color: GREEN}}>✓</span> {info.nom}</span>
            <span style={{color: GREEN}}>{info.prix} €</span>
          </div>
        );
      })}
    </div>
  );
};

export const okCount = (data: HudData, frame: number) =>
  (data.frames[Math.min(frame, data.frames.length - 1)]?.jars ?? []).filter((j) => j.ok && j.id !== 'Bocal_cadeau').length;
