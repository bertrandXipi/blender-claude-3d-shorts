import React, {useState} from 'react';
import {Hud, HudData, okCount, useHud} from './Hud';
import {WORDMARK_BLANC} from './wordmark';

export type Textes = {accroche: string; signature: string; compteur: string; trouve: string; titre: string; titre_accent: string; site: string};
// Textes par défaut = variante « epicerie » (config/variantes/epicerie.json)
const TEXTES: Textes = {
  accroche: 'Votre boutique, vue par une IA', signature: 'Bertrand · Xipirons', compteur: 'Lisibles par l’IA', trouve: '✓ Produit trouvé',
  titre: 'Votre boutique est-elle lisible par', titre_accent: 'l’IA ?', site: 'xipirons.com',
};
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

// Charte Xipirons (~/Sites/xipirons-refonte) : bleu nuit, vert, Mona Sans + JetBrains Mono
const NAVY = '#141a4a';
const GREEN = '#06f274';
const SANS = 'Mona Sans';
const MONO = 'JetBrains Mono';

const useFonts = () => {
  const [handle] = useState(() => delayRender('polices'));
  useState(() => {
    const faces = [
      new FontFace(SANS, `url(${staticFile('fonts/MonaSansVF.woff2')})`, {weight: '200 900', stretch: '75% 125%'}),
      new FontFace(MONO, `url(${staticFile('fonts/JetBrainsMonoVF.woff2')})`, {weight: '100 800'}),
    ];
    Promise.all(faces.map((f) => f.load())).then((loaded) => {
      loaded.forEach((f) => (document.fonts as unknown as Set<FontFace>).add(f));
      continueRender(handle);
    });
    return null;
  });
};

const pop = (frame: number, fps: number) => spring({frame, fps, config: {damping: 14, stiffness: 160}});

const Pill: React.FC<{text: string; tone?: 'navy' | 'green'; dur: number; s: number}> = ({text, tone = 'navy', dur, s}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = pop(frame, fps);
  const out = interpolate(frame, [dur - 8, dur], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const green = tone === 'green';
  return (
    <div style={{
      display: 'inline-flex', alignItems: 'center', gap: 16 * s, padding: `${16 * s}px ${30 * s}px`, borderRadius: 999,
      background: green ? GREEN : NAVY, color: green ? NAVY : '#fff', fontFamily: MONO, fontWeight: 600, fontSize: 34 * s,
      letterSpacing: '-0.01em', opacity: out, transform: `translateY(${(1 - p) * 40}px) scale(${0.9 + 0.1 * p})`,
      boxShadow: '0 10px 30px rgba(20,26,74,.25)',
    }}>
      {!green && <span style={{width: 14 * s, height: 14 * s, borderRadius: 99, background: GREEN, boxShadow: `0 0 12px ${GREEN}`}} />}
      {text}
    </div>
  );
};

const EndCard: React.FC<{v: boolean; k?: number; t: Textes}> = ({v, k = 1, t}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = pop(frame, fps);
  const p2 = pop(frame - 10, fps);
  const s = (v ? 1 : 0.8) * k;
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: v ? 'center' : 'flex-start', padding: v ? '0 60px 170px' : '0 0 80px 90px'}}>
      <div style={{
        background: NAVY, borderRadius: 36 * s, padding: `${44 * s}px ${52 * s}px`, maxWidth: v ? 960 : 900,
        transform: `translateY(${(1 - p) * 120}px)`, opacity: p, boxShadow: '0 30px 80px rgba(0,0,0,.35)',
      }}>
        <div style={{fontFamily: SANS, fontWeight: 800, fontStretch: '112%', color: '#fff', fontSize: 84 * s, lineHeight: 1.02, letterSpacing: '-0.025em'}}>
          {/* mots à trait d'union insécables (« est-elle » ne se coupe pas ; Mona Sans n'a pas U+2011) */}
          {t.titre.split(' ').map((w, i) => <React.Fragment key={i}><span style={{whiteSpace: 'nowrap'}}>{w}</span>{' '}</React.Fragment>)}
          <span style={{color: GREEN, whiteSpace: 'nowrap'}}>{t.titre_accent}</span>
        </div>
        <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 34 * s, opacity: p2}}>
          <Img src={WORDMARK_BLANC} style={{height: 112 * s}} />
          <span style={{fontFamily: MONO, color: GREEN, fontSize: 30 * s, fontWeight: 600}}>{t.site}</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export type FilmProps = {format: 'v' | 'h' | 'c'; overlay?: boolean; duree?: number; hud?: HudData; textes?: Textes};

export const Film: React.FC<FilmProps> = ({format, overlay = false, duree = 12, hud: hudProp, textes}) => {
  useFonts();
  const hud = hudProp ?? useHud(format);
  const t = textes ?? TEXTES;
  const frame = useCurrentFrame();
  const v = format === 'v';
  const k = format === 'c' ? 0.85 : 1; // carré : mise en page 16:9 resserrée
  // l'animation de base fait 12 s ; T() place un repère à la durée du film (même formule que scripts/film.py)
  const T = (f: number) => Math.max(1, Math.round(1 + (f - 1) * (duree / 12)));
  const D = (a: number, b: number) => T(b) - T(a);
  const s = (v ? 1 : 0.85) * k;
  const top: React.CSSProperties = {alignItems: 'center', justifyContent: 'flex-start', paddingTop: v ? 200 : 64};
  const lower: React.CSSProperties = v
    ? {alignItems: 'center', justifyContent: 'flex-end', paddingBottom: 260}
    : {alignItems: 'flex-start', justifyContent: 'flex-end', padding: '0 0 70px 80px'};
  return (
    <AbsoluteFill style={{background: overlay ? 'transparent' : '#000'}}>
      {/* overlay : surcouche seule (fond transparent), composée ensuite par FFmpeg sur le rendu Blender + audio */}
      {!overlay && <OffthreadVideo src={staticFile(`scene_${format}.mp4`)} muted />}
      {!overlay && <Audio src={staticFile('audio.wav')} />}
      {hud && <Hud data={hud} v={v} k={k} />}
      <Sequence from={T(6)} durationInFrames={D(6, 116)}>
        <AbsoluteFill style={top}><Pill s={s} dur={D(6, 116)} text={t.accroche} /></AbsoluteFill>
      </Sequence>
      <Sequence from={T(124)} durationInFrames={D(124, 164)}>
        <AbsoluteFill style={lower}><Pill s={s} dur={D(124, 164)} text={t.signature} /></AbsoluteFill>
      </Sequence>
      <Sequence from={T(172)} durationInFrames={D(172, 256)}>
        <AbsoluteFill style={top}><Pill s={s} dur={D(172, 256)} text={`${t.compteur} : ${hud ? okCount(hud, frame) : 0}/12`} /></AbsoluteFill>
      </Sequence>
      <Sequence from={T(263)} durationInFrames={D(263, 301)}>
        <AbsoluteFill style={top}><Pill s={s} dur={D(263, 301)} tone="green" text={t.trouve} /></AbsoluteFill>
      </Sequence>
      <Sequence from={T(306)}>
        <EndCard v={v} k={k} t={t} />
      </Sequence>
    </AbsoluteFill>
  );
};
