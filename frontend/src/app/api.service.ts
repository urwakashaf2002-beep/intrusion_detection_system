import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, catchError, of, timeout, map } from 'rxjs';
import {
  Schema, Metrics, SeverityRow, Sample, PredictResponse, Health,
} from './models';

/**
 * Local dev (ng serve):  /api/*  is proxied to Flask on 127.0.0.1:5000.
 * GitHub Pages:          calls http://127.0.0.1:5000 directly (works when the
 *                        student runs Flask on the same PC; CORS is enabled).
 * Reference data (schema, metrics, severity, samples) falls back to the static
 * copies in /data/*.json that train_model.py exports, so the site is fully
 * browsable even without the backend.
 */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);
  private readonly local = ['localhost', '127.0.0.1'].includes(window.location.hostname);
  readonly base = this.local ? '/api' : 'http://127.0.0.1:5000';

  health(): Observable<Health | null> {
    return this.http.get<Health>(`${this.base}/health`).pipe(
      timeout(2500), catchError(() => of(null)));
  }

  private withFallback<T>(path: string): Observable<T> {
    return this.http.get<T>(`${this.base}/${path}`).pipe(
      timeout(2500),
      catchError(() => this.http.get<T>(`data/${path}.json`)),
    );
  }

  schema() { return this.withFallback<Schema>('schema'); }
  metrics() { return this.withFallback<Metrics>('metrics'); }
  severity() { return this.withFallback<SeverityRow[]>('severity'); }
  samples() { return this.withFallback<Sample[]>('samples'); }

  predict(payload: Record<string, number>): Observable<PredictResponse> {
    return this.http.post<PredictResponse>(`${this.base}/predict`, payload).pipe(map((r) => r));
  }
}
