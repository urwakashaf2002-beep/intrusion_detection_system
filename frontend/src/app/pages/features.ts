import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DecimalPipe } from '@angular/common';
import { Store } from '../store.service';

@Component({
  selector: 'app-features',
  standalone: true,
  imports: [FormsModule, DecimalPipe],
  template: `
  <section class="wrap page">
    <div class="page-head">
      <h2>Feature Dictionary</h2>
      <p>Types and ranges are fixed in the backend (<code>feature_schema.py</code>).</p>
    </div>

    @if (s.schema(); as sc) {
      <div class="why44 glass">
        <div class="eq"><b>{{ sc.csv_columns }}</b><span>CSV columns</span></div>
        <div class="op">−</div>
        <div class="eq red"><b>{{ sc.removed_columns.length }}</b><span>targets</span></div>
        <div class="op">=</div>
        <div class="eq green"><b>{{ sc.feature_count }}</b><span>inputs</span></div>
        <div class="why-text">
          <p><code>attack_type</code> and <code>label</code> are the answers the model predicts, so they are not inputs.</p>
        </div>
      </div>

      <div class="ftools">
        <input class="search" placeholder="Search…" [ngModel]="q()" (ngModelChange)="q.set($event)" />
        @for (t of types; track t) {
          <button class="chip" [class.active]="type() === t" (click)="type.set(t)">{{ t }}
            @if (t !== 'all') { <em>{{ count(t) }}</em> }
          </button>
        }
      </div>

      <div class="glass table-wrap">
        <table class="dict">
          <thead><tr><th>#</th><th>Feature</th><th>Type</th><th>Range</th><th>Unit</th><th>Typical</th></tr></thead>
          <tbody>
            @for (f of list(); track f.name) {
              <tr [title]="f.description">
                <td class="muted">{{ sc.features.indexOf(f) + 1 }}</td>
                <td><b>{{ f.label }}</b><br /><code>{{ f.name }}</code></td>
                <td><span [class]="'dtype t-' + f.dtype">{{ f.dtype }}</span></td>
                <td class="mono">{{ f.range_text }}</td>
                <td class="muted">{{ f.unit }}</td>
                <td class="mono muted">{{ f.typical[0] | number }} – {{ f.typical[1] | number }}</td>
              </tr>
            }
          </tbody>
        </table>
      </div>
    }
  </section>`,
})
export class Features {
  s = inject(Store);
  q = signal('');
  type = signal('all');
  types = ['all', 'binary', 'integer', 'decimal', 'categorical'];
  list = computed(() => {
    const q = this.q().toLowerCase().trim();
    const t = this.type();
    return (this.s.schema()?.features ?? []).filter((f) =>
      (t === 'all' || f.dtype === t) && (!q || f.name.includes(q) || f.label.toLowerCase().includes(q)));
  });
  count(t: string) { return (this.s.schema()?.features ?? []).filter((f) => f.dtype === t).length; }
}
