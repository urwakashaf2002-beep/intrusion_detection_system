import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { CyberBg } from './cyber-bg';
import { Store } from './store.service';
import { BASE_PAPER, STUDENT } from './literature';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, CyberBg],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  store = inject(Store);
  student = STUDENT;
  paper = BASE_PAPER;
  menuOpen = false;
  links = [
    { path: '/analyzer', label: 'Analyzer' },
    { path: '/models', label: 'Performance' },
    { path: '/features', label: 'Dataset' },
  ];
}
