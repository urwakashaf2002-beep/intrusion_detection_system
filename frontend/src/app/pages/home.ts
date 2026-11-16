import { Component, inject } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { Store } from '../store.service';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [RouterLink, DecimalPipe],
  template: `
  <header class="hero wrap">
    <div class="hero-copy">
      <p class="eyebrow"><span class="blink">▍</span> LSNM2024 · Intrusion Detection</p>
      <h1>Detect the attack.<br /><span class="grad">Rank the danger.</span><br />Explain the why.</h1>
      <p class="lead">Packet-level attack detection with CVSS severity, risk priority and explainable AI.</p>
      <div class="cta">
        <a class="btn primary" routerLink="/analyzer">Launch analyzer →</a>
        <a class="btn ghost" routerLink="/novelty">See the novelty</a>
      </div>
    </div>
    <div class="term glass" aria-hidden="true">
      <div class="term-bar"><i></i><i></i><i></i><span>sentinel&#64;soc:~</span></div>
      <div class="term-body">
        <div class="cmd">$ sentinel --scan</div>
        <div class="ok">[ok] {{ (s.metrics()?.dataset?.rows ?? 100000) | number }} packets · 44 features</div>
        <div class="ok">[ok] detector  : {{ s.metrics()?.binary?.deployed ?? 'LightGBM' }}</div>
        <div class="ok">[ok] severity  : CVSS v3.1 + MITRE ATT&amp;CK</div>
        <div>[..] risk = P(attack) × E[CVSS]</div>
        <div class="cmd">$ awaiting packets<span class="blink">_</span></div>
      </div>
      <div class="radar"><span></span></div>
    </div>
  </header>

  <section class="wrap">
    <div class="stats">
      <div><b>{{ (s.metrics()?.dataset?.rows ?? 100000) | number }}</b><span>packets</span></div>
      <div><b>44</b><span>features</span></div>
      <div><b>15</b><span>attack types</span></div>
      <div><b>{{ s.bestBinary()?.precision ?? '—' }}%</b><span>precision</span></div>
      <div><b>{{ s.bestBinary()?.f1 ?? '—' }}%</b><span>F1 score</span></div>
    </div>

    <div class="cards">
      @for (c of cards; track c.path) {
        <a class="glass card" [routerLink]="c.path">
          <span class="card-ico">{{ c.icon }}</span>
          <b>{{ c.title }}</b>
          <span>{{ c.text }}</span>
          <em>Open →</em>
        </a>
      }
    </div>
  </section>`,
})
export class Home {
  s = inject(Store);
  cards = [
    { path: '/analyzer', icon: '⌁', title: 'Analyzer', text: 'Test a packet and get verdict, risk and explanation.' },
    { path: '/novelty', icon: '◆', title: 'Novelty', text: 'Severity-aware risk triage added to the base paper.' },
    { path: '/models', icon: '▤', title: 'Models', text: 'Paper models vs new models on the same data.' },
    { path: '/features', icon: '≡', title: 'Features', text: '44 inputs with fixed types and ranges.' },
    { path: '/research', icon: '❖', title: 'Research', text: 'Base paper and supporting citations.' },
  ];
}
