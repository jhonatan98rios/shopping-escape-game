/** Everything is synthesised, so there is nothing to download. */
export class Sound {
  private ctx?: AudioContext;
  private out?: GainNode;
  private noise?: AudioBuffer;

  start() {
    if (this.ctx) { void this.ctx.resume(); return; }
    const c = (this.ctx = new AudioContext());
    this.out = c.createGain(); this.out.gain.value = 0.55; this.out.connect(c.destination);
    const b = (this.noise = c.createBuffer(1, c.sampleRate * 4, c.sampleRate)), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    // empty-building rumble: filtered noise that slowly swells
    const n = c.createBufferSource(); n.buffer = b; n.loop = true;
    const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 130;
    const g = c.createGain(); g.gain.value = 0.22;
    const lfo = c.createOscillator(), la = c.createGain(); lfo.frequency.value = 0.07; la.gain.value = 0.09; lfo.connect(la).connect(g.gain);
    n.connect(f).connect(g).connect(this.out); n.start(); lfo.start();
  }
  suspend() { void this.ctx?.suspend(); }

  private burst(freq: number, q: number, gain: number, len: number, type: BiquadFilterType = 'bandpass', delay = 0) {
    if (!this.ctx || !this.out || !this.noise) return;
    const c = this.ctx, t = c.currentTime + delay, s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain();
    s.buffer = this.noise; f.type = type; f.frequency.value = freq; f.Q.value = q;
    g.gain.setValueAtTime(gain, t); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    s.connect(f).connect(g).connect(this.out); s.start(t, Math.random() * 3); s.stop(t + len);
  }
  step(loud: number) {
    const v = 0.85 + Math.random() * 0.3;
    this.burst(150 * v, 1.2, loud * 1.1, 0.11, 'lowpass');
    this.burst(1700 * v, 0.9, loud * 0.12, 0.05);
    this.burst(900 * v, 0.7, loud * 0.05, 0.5, 'bandpass', 0.09); // hall echo
  }
  lighter(on: boolean) { this.burst(4200, 3, 0.5, 0.03); if (on) { this.burst(3000, 1, 0.4, 0.09, 'highpass', 0.06); this.burst(500, 0.6, 0.25, 0.3, 'bandpass', 0.12); } }
  toggle(big: boolean) { this.burst(big ? 260 : 1900, 2, big ? 2.2 : 0.6, big ? 0.22 : 0.04); }
}
