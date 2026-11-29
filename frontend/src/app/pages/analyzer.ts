import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DecimalPipe } from '@angular/common';
import { ApiService } from '../api.service';
import { Store } from '../store.service';
import { FeatureDef, PredictResponse, Sample } from '../models';

type FieldState = { error: string; warn: string };

@Component({
  selector: 'app-analyzer',
  standalone: true,
  imports: [FormsModule, DecimalPipe],
  templateUrl: './analyzer.html',
})
export class Analyzer {
  private api = inject(ApiService);
  s = inject(Store);

  values: Record<string, number | null> = {};
  fieldState = signal<Record<string, FieldState>>({});
  openGroups = signal<Record<string, boolean>>({ frame: true });
  activeSample = signal('');
  loading = signal(false);
  error = signal('');
  serverErrors = signal<{ field: string | null; error: string }[]>([]);
  result = signal<PredictResponse | null>(null);
  private seq = 0;
  readonly quick = ['Benign', 'Remote-Code-Execution', 'Port-Scanning'];

  sampleByName(n: string) { return this.s.samples().find((x) => x.name === n); }
  pick(ev: Event) {
    const sel = ev.target as HTMLSelectElement;
    const x = this.sampleByName(sel.value);
    if (x) this.loadSample(x);
    sel.selectedIndex = 0;
  }

  groups = computed(() => {
    const sc = this.s.schema();
    if (!sc) return [] as { key: string; title: string; fields: FeatureDef[] }[];
    return Object.entries(sc.groups).map(([key, title]) => ({
      key, title, fields: sc.features.filter((f) => f.group === key),
    }));
  });

  constructor() {
    effect(() => { if (this.s.schema() && !Object.keys(this.values).length) this.clear(); });
  }

  toggleGroup(key: string) { this.openGroups.update((g) => ({ ...g, [key]: !g[key] })); }
  expandAll(open: boolean) {
    const g: Record<string, boolean> = {};
    for (const x of this.groups()) g[x.key] = open;
    this.openGroups.set(g);
  }

  clear() {
    for (const f of this.s.schema()?.features ?? []) this.values[f.name] = null;
    this.fieldState.set({});
    this.error.set('');
    this.serverErrors.set([]);
    this.result.set(null);
    this.activeSample.set('');
  }

  loadSample(x: Sample) {
    this.clear();
    for (const [k, v] of Object.entries(x.values)) this.values[k] = v;
    this.activeSample.set(x.name);
    this.validateAll();
    if (this.s.online()) this.submit();
  }

  check(f: FeatureDef): FieldState {
    const raw = this.values[f.name];
    if (raw === null || raw === undefined || (raw as unknown) === '') return { error: 'required', warn: '' };
    const v = Number(raw);
    if (!Number.isFinite(v)) return { error: 'not a number', warn: '' };
    if (f.dtype !== 'decimal' && !Number.isInteger(v)) return { error: 'whole number only', warn: '' };
    if (f.dtype === 'binary' && v !== 0 && v !== 1) return { error: 'must be 0 or 1', warn: '' };
    if (f.allowed && !f.allowed.includes(v)) return { error: `allowed ${f.range_text}`, warn: '' };
    if (v < f.min || v > f.max) return { error: `range ${f.min} – ${f.max}`, warn: '' };
    const [lo, hi] = f.typical;
    if (f.dtype !== 'binary' && (v < lo || v > hi)) return { error: '', warn: `unusual (typical ${lo} – ${hi})` };
    return { error: '', warn: '' };
  }

  onInput(f: FeatureDef) { this.fieldState.update((st) => ({ ...st, [f.name]: this.check(f) })); }

  validateAll(): number {
    const st: Record<string, FieldState> = {};
    let bad = 0;
    for (const f of this.s.schema()?.features ?? []) {
      st[f.name] = this.check(f);
      if (st[f.name].error) bad++;
    }
    this.fieldState.set(st);
    return bad;
  }

  groupErrors(fields: FeatureDef[]) {
    const st = this.fieldState();
    return fields.filter((f) => st[f.name]?.error && st[f.name].error !== 'required').length;
  }
  groupFilled(fields: FeatureDef[]) {
    return fields.filter((f) => this.values[f.name] !== null && (this.values[f.name] as unknown) !== '').length;
  }

  submit() {
    this.error.set('');
    this.serverErrors.set([]);
    const bad = this.validateAll();
    if (bad) {
      this.error.set(`${bad} field(s) missing or out of range.`);
      this.expandAll(true);
      return;
    }
    if (!this.s.online()) {
      this.error.set('Backend offline — run: python backend/app.py');
      return;
    }
    const payload: Record<string, number> = {};
    for (const f of this.s.schema()!.features) payload[f.name] = Number(this.values[f.name]);
    this.loading.set(true);
    this.api.predict(payload).subscribe({
      next: (r) => {
        this.result.set(r);
        this.loading.set(false);
        this.s.alerts.update((a) => [{
          id: ++this.seq, time: new Date().toLocaleTimeString(),
          source: this.activeSample() || 'manual', type: r.attack_type,
          risk: r.risk.risk_score, priority: r.risk.priority.code,
          label: r.risk.priority.label, verdict: r.prediction,
        }, ...a].sort((x, y) => y.risk - x.risk).slice(0, 8));
        if (window.innerWidth < 1100) {
          setTimeout(() => document.getElementById('result')?.scrollIntoView({ behavior: 'smooth' }), 50);
        }
      },
      error: (e) => {
        this.loading.set(false);
        this.serverErrors.set(e.error?.details ?? []);
        this.error.set(`API ${e.status || ''}: ${e.error?.error || e.message || 'request failed'}`);
      },
    });
  }

  pct(p: number, d = 1) { return (p * 100).toFixed(d) + '%'; }
  ratingClass(r: string) { return 'sev-' + (r || 'none').toLowerCase(); }
  prioClass(c: string) { return 'prio-' + (c || 'p5').toLowerCase(); }
  gaugeDash(score: number) {
    const len = Math.PI * 80;
    return `${(Math.max(0, Math.min(100, score)) / 100) * len} ${len}`;
  }
  barWidth(c: number) {
    const m = Math.max(0.0001, ...(this.result()?.explanation ?? []).map((x) => Math.abs(x.contribution)));
    return (Math.abs(c) / m) * 50 + '%';
  }
  fmt(v: number) { return Number.isInteger(v) ? v.toLocaleString() : v.toString(); }
}
