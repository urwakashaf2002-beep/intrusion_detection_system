import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { App } from './app';
import { Analyzer } from './pages/analyzer';
import { routes } from './app.routes';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App, Analyzer],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter(routes)],
    }).compileComponents();
  });

  it('should create the app shell', () => {
    expect(TestBed.createComponent(App).componentInstance).toBeTruthy();
  });

  it('has a separate route for every page', () => {
    const paths = routes.map((r) => r.path);
    for (const p of ['', 'analyzer', 'novelty', 'models', 'features', 'research']) expect(paths).toContain(p);
  });

  it('analyzer accepts in-range and rejects out-of-range values', () => {
    const a = TestBed.createComponent(Analyzer).componentInstance;
    const f = { name: 'dns_query_length', label: 'DNS query length', group: 'dns', dtype: 'integer' as const,
      unit: 'characters', min: 0, max: 253, allowed: null, observed: [0, 89] as [number, number],
      typical: [0, 26] as [number, number], description: '', range_text: '0 - 253' };
    a.values[f.name] = 20;  expect(a.check(f).error).toBe('');
    a.values[f.name] = 300; expect(a.check(f).error).toContain('range');
    a.values[f.name] = 2.5; expect(a.check(f).error).toContain('whole');
    a.values[f.name] = 80;  expect(a.check(f).warn).toContain('unusual');
  });
});
