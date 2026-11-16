import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { CyberBg } from './cyber-bg';
import { Store } from './store.service';
import { STUDENT } from './literature';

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
  menuOpen = false;
  links = [
    { path: '/analyzer', label: 'Analyzer' },
    { path: '/novelty', label: 'Novelty' },
    { path: '/models', label: 'Models' },
    { path: '/features', label: 'Features' },
    { path: '/research', label: 'Research' },
  ];
}
