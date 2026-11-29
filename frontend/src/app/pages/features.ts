import { Component, computed, inject, signal } from '@angular/core';
import { Store } from '../store.service';

@Component({
  selector: 'app-features',
  standalone: true,
  template: `
  <section class="wrap page">
    <div class="page-head">
      <span class="eyebrow-sm">Dataset</span>
      <h2>LSNM2024 · 100,000 packets</h2>
      <p>Every input has a fixed type and range, enforced by the API.</p>
    </div>

    @if (s.schema(); as sc) {
      <div class="stat-row">
        <div class="glass stat"><b>{{ sc.csv_columns }}</b><span>columns in dataset</span></div>
        <div class="glass stat"><b>{{ sc.feature_count }}</b><span>model inputs</span></div>
        <div class="glass stat"><b>{{ sc.removed_columns.length }}</b><span>target labels</span></div>
        <div class="glass stat"><b>16</b><span>traffic classes</span></div>
      </div>

      <div class="tabs scroll">
        @for (g of groups(); track g.key) {
          <button [class.active]="group() === g.key" (click)="group.set(g.key)">{{ g.title }} <em>{{ g.count }}</em></button>
        }
      </div>

      <div class="glass table-wrap">
        <table class="dict">
          <thead><tr><th>Feature</th><th>Type</th><th>Allowed range</th><th>Unit</th></tr></thead>
          <tbody>
            @for (f of list(); track f.name) {
              <tr [title]="f.description">
                <td><b>{{ f.label }}</b></td>
                <td><span [class]="'dtype t-' + f.dtype">{{ f.dtype }}</span></td>
                <td class="mono">{{ f.range_text }}</td>
                <td class="muted">{{ f.unit }}</td>
              </tr>
            }
          </tbody>
        </table>
      </div>
      <p class="fine">Hover a row for its description. <code>attack_type</code> and <code>label</code> are targets, so they are not model inputs.</p>
    }
  </section>`,
})
export class Features {
  s = inject(Store);
  group = signal('frame');
  groups = computed(() => {
    const sc = this.s.schema();
    if (!sc) return [];
    return Object.entries(sc.groups).map(([key, title]) => ({
      key, title, count: sc.features.filter((f) => f.group === key).length,
    }));
  });
  list = computed(() => (this.s.schema()?.features ?? []).filter((f) => f.group === this.group()));
}
