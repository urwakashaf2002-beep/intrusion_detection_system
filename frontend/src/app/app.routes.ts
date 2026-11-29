import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', title: 'SENTINEL·LSNM', loadComponent: () => import('./pages/home').then((m) => m.Home) },
  { path: 'analyzer', title: 'Analyzer · SENTINEL', loadComponent: () => import('./pages/analyzer').then((m) => m.Analyzer) },
  { path: 'models', title: 'Performance · SENTINEL', loadComponent: () => import('./pages/models').then((m) => m.Models) },
  { path: 'features', title: 'Dataset · SENTINEL', loadComponent: () => import('./pages/features').then((m) => m.Features) },
  { path: '**', redirectTo: '' },
];
