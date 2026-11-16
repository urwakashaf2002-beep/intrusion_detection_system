import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', title: 'SENTINEL·LSNM', loadComponent: () => import('./pages/home').then((m) => m.Home) },
  { path: 'analyzer', title: 'Analyzer · SENTINEL', loadComponent: () => import('./pages/analyzer').then((m) => m.Analyzer) },
  { path: 'novelty', title: 'Novelty · SENTINEL', loadComponent: () => import('./pages/novelty').then((m) => m.Novelty) },
  { path: 'models', title: 'Models · SENTINEL', loadComponent: () => import('./pages/models').then((m) => m.Models) },
  { path: 'features', title: 'Features · SENTINEL', loadComponent: () => import('./pages/features').then((m) => m.Features) },
  { path: 'research', title: 'Research · SENTINEL', loadComponent: () => import('./pages/research').then((m) => m.Research) },
  { path: '**', redirectTo: '' },
];
