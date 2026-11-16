import { Component, inject } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { Store } from '../store.service';

@Component({
  selector: 'app-novelty',
  standalone: true,
  imports: [DecimalPipe],
  template: `
  <section class="wrap page">
    <div class="page-head">
      <h2>Novelty — Severity-Aware Risk Triage</h2>
      <p>The paper says <em>which</em> attack. We add <b>how dangerous</b>, <b>what first</b> and <b>why</b>.</p>
    </div>

    <div class="compare">
      <div class="glass cmp">
        <span class="kicker">Base paper</span>
        <ul>
          <li class="x">Attack / attack type only</li>
          <li class="x">All alerts look equally urgent</li>
          <li class="x">No explanation</li>
          <li class="x">No input validation</li>
        </ul>
      </div>
      <div class="glass cmp good">
        <span class="kicker">This work</span>
        <ul>
          <li class="v">CVSS v3.1 severity + MITRE ATT&amp;CK</li>
          <li class="v">0–100 risk score → P1–P5 priority</li>
          <li class="v">TreeSHAP explanation per packet</li>
          <li class="v">Fixed, typed input ranges</li>
        </ul>
      </div>
    </div>

    <div class="pipeline">
      @for (p of steps; track p[0]) {
        <div class="step glass"><span>{{ p[0] }}</span><b>{{ p[1] }}</b><em>{{ p[2] }}</em></div>
      }
    </div>

    <div class="formula-card glass">
      <span class="kicker">Risk model</span>
      <p class="big-formula">R = 100 · P(attack) · <span>E[CVSS]</span> / 10</p>
      <p class="bands">
        <b class="prio-p1">≥75 P1</b><b class="prio-p2">≥50 P2</b><b class="prio-p3">≥25 P3</b>
        <b class="prio-p4">≥5 P4</b><b class="prio-p5">&lt;5 P5</b>
      </p>
    </div>

    <h3 class="sub">Severity table</h3>
    <div class="glass table-wrap">
      <table>
        <thead><tr><th>Attack type</th><th>CVSS</th><th>Rating</th><th>MITRE</th><th>Tactic</th></tr></thead>
        <tbody>
          @for (r of s.severity(); track r.attack_type) {
            <tr [title]="r.reason">
              <td><b>{{ r.attack_type }}</b></td>
              <td><span [class]="'score sev-' + r.rating.toLowerCase()">{{ r.cvss | number: '1.1-1' }}</span></td>
              <td [class]="'sev-' + r.rating.toLowerCase()">{{ r.rating }}</td>
              <td class="mono">{{ r.technique }}</td>
              <td class="muted">{{ r.tactic }}</td>
            </tr>
          }
        </tbody>
      </table>
    </div>
  </section>`,
})
export class Novelty {
  s = inject(Store);
  steps = [
    ['01', 'Validate', '44 typed inputs'],
    ['02', 'Detect', 'P(attack)'],
    ['03', 'Classify', 'attack type'],
    ['04', 'Score', 'CVSS × P'],
    ['05', 'Triage', 'P1–P5 + SHAP'],
  ];
}
