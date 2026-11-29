import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { Store } from '../store.service';

interface FeedItem { id: number; name: string; cvss: number; rating: string; time: string }

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [RouterLink, DecimalPipe],
  template: `
  <header class="hero wrap">
    <div class="hero-copy">
      <p class="eyebrow"><span class="blink">▍</span> LSNM2024 · Intrusion Detection</p>
      <h1>Detect the attack.<br /><span class="grad">Rank the danger.</span><br />Explain the why.</h1>
      <p class="lead">Every packet gets a verdict, a severity, a priority and a reason.</p>
      <div class="cta">
        <a class="btn primary" routerLink="/analyzer">Analyze a packet →</a>
        <a class="btn ghost" routerLink="/models">See results</a>
      </div>
    </div>

    <div class="feed glass" aria-label="Sample threat feed">
      <div class="feed-head">
        <span class="live"><i></i>LIVE FEED</span>
        <em>sample packets · LSNM2024</em>
      </div>
      @for (f of feed(); track f.id) {
        <div class="feed-row" [class]="'feed-row sev-row-' + f.rating.toLowerCase()">
          <span class="feed-time">{{ f.time }}</span>
          <span class="feed-name">{{ f.name }}</span>
          <span [class]="'feed-badge sev-' + f.rating.toLowerCase()">{{ f.rating === 'None' ? 'SAFE' : (f.cvss | number: '1.1-1') }}</span>
        </div>
      }
      <div class="radar"><span></span></div>
    </div>
  </header>

  <section class="wrap">
    <div class="stats four">
      <div><b>{{ (s.metrics()?.dataset?.rows ?? 100000) | number }}</b><span>packets</span></div>
      <div><b>{{ s.bestBinary()?.accuracy ?? '—' }}%</b><span>accuracy</span></div>
      <div><b>{{ s.bestBinary()?.precision ?? '—' }}%</b><span>precision</span></div>
      <div><b>15</b><span>attack types</span></div>
    </div>
  </section>

  <section class="wrap home-sec">
    <div class="sec-title"><span class="eyebrow-sm">How it works</span><h2>From packet to priority</h2></div>
    <div class="flow">
      @for (st of steps; track st.n) {
        <div class="flow-step glass">
          <span class="flow-ico">{{ st.icon }}</span>
          <b>{{ st.title }}</b>
          <em>{{ st.text }}</em>
        </div>
      }
    </div>
  </section>

  <section class="wrap home-sec">
    <div class="sec-title"><span class="eyebrow-sm">Severity</span><h2>Not every attack is equal</h2></div>
    <div class="glass ladder">
      @for (g of ladder(); track g.cvss) {
        <div class="ladder-row">
          <span class="ladder-name">{{ g.names }}</span>
          <div class="ladder-track"><i [class]="'lad-' + g.rating.toLowerCase()" [style.width]="(g.cvss * 10) + '%'"></i></div>
          <b [class]="'sev-' + g.rating.toLowerCase()">{{ g.cvss | number: '1.1-1' }}</b>
        </div>
      }
      <div class="ladder-foot"><span>CVSS v3.1 base score</span><span>risk = P(attack) × severity → P1 … P5</span></div>
    </div>
  </section>

  <section class="wrap home-sec">
    <div class="cta-band glass">
      <div><h3>See it on a real packet</h3><p>Pick a sample and get the verdict in one click.</p></div>
      <a class="btn primary" routerLink="/analyzer">Open analyzer →</a>
    </div>
  </section>`,
})
export class Home {
  s = inject(Store);
  steps = [
    { n: 1, icon: '⛨', title: 'Validate', text: '44 typed, range-checked inputs' },
    { n: 2, icon: '◎', title: 'Detect', text: 'LightGBM: attack or benign' },
    { n: 3, icon: '◈', title: 'Score', text: 'CVSS severity × probability' },
    { n: 4, icon: '⚑', title: 'Triage', text: 'P1–P5 priority + SHAP reason' },
  ];

  /** severity groups: attacks sharing a CVSS score are shown on one bar */
  ladder = computed(() => {
    const groups = new Map<number, { cvss: number; rating: string; names: string[] }>();
    for (const r of this.s.severity()) {
      if (r.attack_type === 'Benign') continue;
      const g = groups.get(r.cvss) ?? { cvss: r.cvss, rating: r.rating, names: [] };
      g.names.push(r.attack_type.replace(/-/g, ' '));
      groups.set(r.cvss, g);
    }
    return [...groups.values()].sort((a, b) => b.cvss - a.cvss).map((g) => ({ ...g, names: g.names.join(' · ') }));
  });

  feed = signal<FeedItem[]>([]);
  private i = 0;
  private seq = 0;

  constructor() {
    const t = setInterval(() => this.tick(), 1800);
    inject(DestroyRef).onDestroy(() => clearInterval(t));
  }

  private tick() {
    const samples = this.s.samples();
    if (!samples.length) return;
    const smp = samples[this.i++ % samples.length];
    const sev = this.s.severity().find((r) => r.attack_type === smp.name);
    const item: FeedItem = {
      id: ++this.seq,
      name: smp.name.replace(/-/g, ' '),
      cvss: sev?.cvss ?? 0,
      rating: sev?.rating ?? 'None',
      time: new Date().toLocaleTimeString([], { hour12: false }),
    };
    this.feed.update((f) => [item, ...f].slice(0, 6));
  }
}
