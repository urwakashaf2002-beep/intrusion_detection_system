import { Component, computed, inject } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { Store } from '../store.service';

@Component({
  selector: 'app-models',
  standalone: true,
  imports: [DecimalPipe],
  template: `
  <section class="wrap page">
    <div class="page-head">
      <span class="eyebrow-sm">Performance</span>
      <h2>Model results</h2>
      <p>Tested on 20,000 unseen packets.</p>
    </div>

    @if (s.metrics(); as m) {
      <div class="kpis">
        <div class="glass kpi"><span>Accuracy</span><b>{{ s.bestBinary()?.accuracy }}%</b></div>
        <div class="glass kpi"><span>Precision</span><b>{{ s.bestBinary()?.precision }}%</b></div>
        <div class="glass kpi"><span>Recall</span><b>{{ s.bestBinary()?.recall }}%</b></div>
        <div class="glass kpi"><span>F1</span><b>{{ s.bestBinary()?.f1 }}%</b></div>
        <div class="glass kpi"><span>Attack type</span><b>{{ s.bestMulti()?.accuracy }}%</b></div>
      </div>

      <div class="tabs">
        <button [class.active]="tab === 'binary'" (click)="tab = 'binary'">Benign vs Attack</button>
        <button [class.active]="tab === 'multi'" (click)="tab = 'multi'">Attack type (16)</button>
      </div>

      <div class="glass table-wrap">
        @if (tab === 'binary') {
          <table class="bench">
            <thead><tr><th>Model</th><th></th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th><th>AUC</th></tr></thead>
            <tbody>
              @for (r of binary(); track r.model) {
                <tr [class.deployed]="r.model === m.binary.deployed">
                  <td><b>{{ r.model }}</b> @if (r.model === m.binary.deployed) { <span class="tag-dep">deployed</span> }</td>
                  <td><span class="fam" [class.new]="r.family === 'new'">{{ r.family === 'new' ? 'NEW' : 'paper' }}</span></td>
                  <td>{{ r.accuracy }}</td><td>{{ r.precision }}</td><td>{{ r.recall }}</td>
                  <td class="barcell"><i [style.width]="bar(r.f1, 30)"></i><span>{{ r.f1 }}</span></td><td>{{ r.roc_auc }}</td>
                </tr>
              }
            </tbody>
          </table>
        } @else {
          <table class="bench">
            <thead><tr><th>Model</th><th></th><th>Accuracy</th><th>Macro F1</th><th>Weighted F1</th></tr></thead>
            <tbody>
              @for (r of multi(); track r.model) {
                <tr [class.deployed]="r.model === m.multiclass.deployed">
                  <td><b>{{ r.model }}</b> @if (r.model === m.multiclass.deployed) { <span class="tag-dep">deployed</span> }</td>
                  <td><span class="fam" [class.new]="r.family === 'new'">{{ r.family === 'new' ? 'NEW' : 'paper' }}</span></td>
                  <td>{{ r.accuracy }}</td>
                  <td class="barcell"><i [style.width]="bar(r.f1_macro, 30)"></i><span>{{ r.f1_macro }}</span></td><td>{{ r.f1_weighted }}</td>
                </tr>
              }
            </tbody>
          </table>
        }
      </div>

      <div class="two">
        <div class="glass panel">
          <h4>Confusion matrix</h4>
          @let cm = m.binary.confusion_matrix;
          <div class="cm">
            <span></span><span class="cm-h">Pred Benign</span><span class="cm-h">Pred Attack</span>
            <span class="cm-h">Benign</span><b class="tn">{{ cm[0][0] | number }}</b><b class="fp">{{ cm[0][1] | number }}</b>
            <span class="cm-h">Attack</span><b class="fn">{{ cm[1][0] | number }}</b><b class="tp">{{ cm[1][1] | number }}</b>
          </div>
        </div>
        <div class="glass panel">
          <div class="q-head"><h4>F1 per attack type</h4>
            <button class="link" (click)="allClasses = !allClasses">{{ allClasses ? 'show less' : 'show all 16' }}</button></div>
          @for (c of (allClasses ? m.multiclass.per_class : m.multiclass.per_class.slice(0, 6)); track c.class) {
            <div class="hbar" [title]="'test samples: ' + c.support"><span>{{ c.class }}</span>
              <div><i [class.weak]="c.f1 < 80" [style.width]="c.f1 + '%'"></i></div><b>{{ c.f1 }}</b></div>
          }
        </div>
      </div>
    }
  </section>`,
})
export class Models {
  s = inject(Store);
  tab: 'binary' | 'multi' = 'binary';
  allClasses = false;
  binary = computed(() => [...(this.s.metrics()?.binary.results ?? [])].sort((a, b) => b.f1 - a.f1));
  multi = computed(() => [...(this.s.metrics()?.multiclass.results ?? [])].sort((a, b) => b.f1_macro - a.f1_macro));
  bar(v: number, lo: number) { return Math.max(2, ((v - lo) / (100 - lo)) * 100) + '%'; }
}
