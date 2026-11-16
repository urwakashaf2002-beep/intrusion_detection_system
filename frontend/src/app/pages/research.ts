import { Component } from '@angular/core';
import { BASE_PAPER, LITERATURE } from '../literature';

@Component({
  selector: 'app-research',
  standalone: true,
  template: `
  <section class="wrap page">
    <div class="page-head">
      <h2>Research</h2>
      <p>Base paper and the sources behind each part of the novelty.</p>
    </div>

    <div class="glass paper">
      <span class="kicker">Base paper · 2025</span>
      <h3>{{ paper.title }}</h3>
      <p>{{ paper.authors }} · <a [href]="'https://doi.org/' + paper.doi" target="_blank" rel="noopener">{{ paper.venue }}</a></p>
    </div>

    <div class="refs">
      @for (r of refs; track r.id) {
        <a class="glass ref" [href]="r.link" target="_blank" rel="noopener" [title]="r.use">
          <span class="ref-id">[{{ r.id }}]</span>
          <span [class]="'ref-tag t-' + r.tag.toLowerCase()">{{ r.tag }}</span>
          <b>{{ r.title }}</b>
          <span class="ref-cite">{{ r.cite }} · {{ r.venue }}</span>
        </a>
      }
    </div>
  </section>`,
})
export class Research {
  paper = BASE_PAPER;
  refs = LITERATURE.filter((r) => r.tag !== 'Base');
}
