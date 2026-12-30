'use client';
import { useEffect, useRef, useState } from 'react';
import type { Engine, Hud } from './engine';
import type { MallState } from './types';
import { PRESETS, loadQuality, loadResolution, RESOLUTIONS, saveQuality, saveResolution, type Quality, type Resolution } from './quality';

const LEVELS: [Quality, string][] = [['low', 'Baixo'], ['medium', 'Médio'], ['high', 'Alto'], ['max', 'Máximo']];
const STATES: [MallState, string][] = [['outbreak', 'Surto'], ['before', 'Antes do surto']];
const CONTROLS: [string, string][] = [['W A S D', 'andar'], ['Shift', 'correr'], ['C', 'agachar'], ['F', 'isqueiro'], ['E', 'interagir'], ['Esc', 'pausar']];
const TOUCH_CONTROLS: [string, string][] = [['Polegar esquerdo', 'andar'], ['Empurrar até o fim', 'correr'], ['Polegar direito', 'olhar']];

export default function Game() {
  const canvas = useRef<HTMLCanvasElement>(null), engine = useRef<Engine | null>(null);
  const [progress, setProgress] = useState(0), [ready, setReady] = useState(false), [playing, setPlaying] = useState(false), [started, setStarted] = useState(false), [quality, setQuality] = useState<Quality>('max'), [state, setState] = useState<MallState>('outbreak');
  const [error, setError] = useState<string | null>(null), [hud, setHud] = useState<Hud>({ prompt: null, area: null, stats: null, crouch: false, lighter: false });
  const [touch, setTouch] = useState(false), [resolution, setResolution] = useState<Resolution>(1);

  useEffect(() => {
    let dead = false;
    (async () => {
      const st: MallState = new URLSearchParams(location.search).get('map') === 'before' ? 'before' : 'outbreak';
      setState(st); setTouch(matchMedia('(pointer: coarse)').matches);
      const [{ World }, { Engine }] = await Promise.all([import('./world'), import('./engine')]);
      const q = loadQuality(), res = loadResolution(); setQuality(q); setResolution(res);
      const world = await World.load('/map', st, PRESETS[q].lite, (f) => !dead && setProgress(f));
      if (dead) return;
      const e = new Engine(canvas.current!, world, setHud, (p) => { setPlaying(p); if (p) setStarted(true); }, q, res);
      engine.current = e;
      if (process.env.NODE_ENV !== 'production' || location.search.includes('debug')) (window as unknown as { mall: Engine }).mall = e;
      e.start(); setReady(true);
    })().catch((e) => { console.error(e); if (!dead) setError(String(e?.message ?? e)); });
    return () => { dead = true; engine.current?.dispose(); engine.current = null; };
  }, []);

  // the tap that starts the game says which controls to show, so laptops with a touch screen get either
  const play = (e: React.MouseEvent) => {
    if (!ready) return;
    const byTouch = (e.nativeEvent as PointerEvent).pointerType === 'touch';
    setTouch(byTouch); void engine.current?.play(byTouch);
  };

  return (
    <main className={touch ? 'touch' : ''}>
      <canvas ref={canvas} />
      {/* full-screen layers cost weak phones a lot */}
      {!PRESETS[quality].lite && <><div className="vignette" /><div className="grain" /></>}
      {playing && <div className="dot" />}
      {playing && touch && (
        <>
          <div className="stick"><i /></div>
          <div className="pads">
            <button type="button" aria-pressed={hud.lighter} onPointerDown={() => engine.current?.toggleLighter()}>Isqueiro</button>
            <button type="button" aria-pressed={hud.crouch} onPointerDown={() => engine.current?.toggleCrouch()}>Agachar</button>
          </div>
          {hud.prompt && <button type="button" className="use" onPointerDown={() => engine.current?.interact()}>{hud.prompt}</button>}
          {/* no click comes while another finger is down; preventDefault keeps this tap from also hitting the menu */}
          <button type="button" className="pause" aria-label="Pausar" onClick={() => engine.current?.setPlaying(false)} onTouchEnd={(e) => { e.preventDefault(); engine.current?.setPlaying(false); }}><i /></button>
        </>
      )}
      {playing && !touch && hud.prompt && <div className="prompt"><kbd>E</kbd>{hud.prompt}</div>}
      {playing && hud.area && <div className="area" key={hud.area.id}><b>{hud.area.title}</b><span>{hud.area.sub}</span></div>}
      {hud.stats && <pre className="stats">{hud.stats}</pre>}
      {!playing && (
        <div className={`menu ${started ? 'paused' : ''}`} onClick={play}>
          <h1>Aurora Shopping</h1>
          {error ? <p className="error">Não deu para carregar: {error}</p>
            : ready ? <button type="button">{started ? 'Continuar' : 'Entrar'}</button>
            : <div className="bar"><i style={{ width: `${progress * 100}%` }} /></div>}
          <div className="options">
          <fieldset onClick={(e) => e.stopPropagation()}>
            <legend>Mapa</legend>
            {STATES.map(([s, label]) => <label key={s}><input type="radio" name="state" checked={state === s} onChange={() => { location.search = s === 'before' ? '?map=before' : ''; }} /><span>{label}</span></label>)}
          </fieldset>
          <fieldset onClick={(e) => e.stopPropagation()}>
            <legend>Gráficos</legend>
            {LEVELS.map(([q, label]) => <label key={q}><input type="radio" name="quality" checked={quality === q} onChange={() => { setQuality(q); saveQuality(q); engine.current?.setQuality(q); }} /><span>{label}</span></label>)}
          </fieldset>
          <fieldset onClick={(e) => e.stopPropagation()}>
            <legend>Resolução</legend>
            {RESOLUTIONS.map((r) => <label key={r}><input type="radio" name="resolution" checked={resolution === r} onChange={() => { setResolution(r); saveResolution(r); engine.current?.setResolution(r); }} /><span>{r * 100}%</span></label>)}
          </fieldset>
          </div>
          <dl>{(touch ? TOUCH_CONTROLS : CONTROLS).map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
        </div>
      )}
    </main>
  );
}
