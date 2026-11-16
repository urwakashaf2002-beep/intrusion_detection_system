import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { ApiService } from './api.service';
import { Schema, Metrics, SeverityRow, Sample, Health, AlertItem } from './models';

/** Shared state for all pages: loaded once, kept while navigating. */
@Injectable({ providedIn: 'root' })
export class Store {
  private api = inject(ApiService);

  schema = signal<Schema | null>(null);
  metrics = signal<Metrics | null>(null);
  severity = signal<SeverityRow[]>([]);
  samples = signal<Sample[]>([]);
  health = signal<Health | null>(null);
  checked = signal(false);
  alerts = signal<AlertItem[]>([]);

  online = computed(() => !!this.health());
  bestBinary = computed(() => {
    const m = this.metrics();
    return m?.binary.results.find((r) => r.model === m.binary.deployed) ?? null;
  });
  bestMulti = computed(() => {
    const m = this.metrics();
    return m?.multiclass.results.find((r) => r.model === m.multiclass.deployed) ?? null;
  });

  constructor() {
    this.api.schema().subscribe((s) => this.schema.set(s));
    this.api.metrics().subscribe((m) => this.metrics.set(m));
    this.api.severity().subscribe((s) => this.severity.set(s));
    this.api.samples().subscribe((s) => this.samples.set(s));
    this.ping();
    const t = setInterval(() => this.ping(), 5000);
    inject(DestroyRef).onDestroy(() => clearInterval(t));
  }

  ping() {
    this.api.health().subscribe((h) => { this.health.set(h); this.checked.set(true); });
  }

  ratingOf(name: string) {
    return this.severity().find((r) => r.attack_type === name)?.rating ?? 'None';
  }
}
