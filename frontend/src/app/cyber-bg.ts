import { Component, ElementRef, OnDestroy, AfterViewInit, viewChild, NgZone, inject } from '@angular/core';

interface Node { x: number; y: number; vx: number; vy: number; r: number }
interface Packet { a: number; b: number; t: number; speed: number; hostile: boolean }

/** Full-screen animated "network" backdrop: drifting hosts, links and packets. */
@Component({
  selector: 'app-cyber-bg',
  standalone: true,
  template: `<canvas #c class="bg-canvas" aria-hidden="true"></canvas>
             <div class="bg-grid" aria-hidden="true"></div>
             <div class="bg-vignette" aria-hidden="true"></div>`,
})
export class CyberBg implements AfterViewInit, OnDestroy {
  private canvas = viewChild.required<ElementRef<HTMLCanvasElement>>('c');
  private zone = inject(NgZone);
  private raf = 0;
  private nodes: Node[] = [];
  private packets: Packet[] = [];
  private w = 0;
  private h = 0;
  private dpr = 1;
  private onResize = () => this.resize();

  ngAfterViewInit() {
    this.resize();
    window.addEventListener('resize', this.onResize);
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.zone.runOutsideAngular(() => (reduce ? this.draw(0) : this.loop()));
  }

  ngOnDestroy() {
    cancelAnimationFrame(this.raf);
    window.removeEventListener('resize', this.onResize);
  }

  private resize() {
    const c = this.canvas().nativeElement;
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.w = window.innerWidth;
    this.h = window.innerHeight;
    c.width = this.w * this.dpr;
    c.height = this.h * this.dpr;
    const count = Math.round(Math.min(90, (this.w * this.h) / 16000));
    this.nodes = Array.from({ length: count }, () => ({
      x: Math.random() * this.w, y: Math.random() * this.h,
      vx: (Math.random() - 0.5) * 0.25, vy: (Math.random() - 0.5) * 0.25,
      r: Math.random() * 1.6 + 0.8,
    }));
    this.packets = [];
  }

  private loop = () => {
    this.draw(1);
    this.raf = requestAnimationFrame(this.loop);
  };

  private draw(step: number) {
    const ctx = this.canvas().nativeElement.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    ctx.clearRect(0, 0, this.w, this.h);
    const maxD = 150;
    const N = this.nodes;

    for (const n of N) {
      n.x += n.vx * step; n.y += n.vy * step;
      if (n.x < 0 || n.x > this.w) n.vx *= -1;
      if (n.y < 0 || n.y > this.h) n.vy *= -1;
    }

    const links: [number, number][] = [];
    for (let i = 0; i < N.length; i++) {
      for (let j = i + 1; j < N.length; j++) {
        const dx = N[i].x - N[j].x, dy = N[i].y - N[j].y;
        const d = Math.hypot(dx, dy);
        if (d < maxD) {
          links.push([i, j]);
          ctx.strokeStyle = `rgba(34, 211, 238, ${0.13 * (1 - d / maxD)})`;
          ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(N[i].x, N[i].y); ctx.lineTo(N[j].x, N[j].y); ctx.stroke();
        }
      }
    }

    if (step && links.length && this.packets.length < 26 && Math.random() < 0.18) {
      const [a, b] = links[Math.floor(Math.random() * links.length)];
      this.packets.push({ a, b, t: 0, speed: 0.008 + Math.random() * 0.012, hostile: Math.random() < 0.22 });
    }
    this.packets = this.packets.filter((p) => p.t <= 1);
    for (const p of this.packets) {
      p.t += p.speed * step;
      const A = N[p.a], Bn = N[p.b];
      if (!A || !Bn) { p.t = 2; continue; }
      const x = A.x + (Bn.x - A.x) * p.t, y = A.y + (Bn.y - A.y) * p.t;
      const col = p.hostile ? '255, 59, 107' : '16, 240, 160';
      const g = ctx.createRadialGradient(x, y, 0, x, y, 7);
      g.addColorStop(0, `rgba(${col}, 0.9)`); g.addColorStop(1, `rgba(${col}, 0)`);
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(x, y, 7, 0, Math.PI * 2); ctx.fill();
    }

    for (const n of N) {
      ctx.fillStyle = 'rgba(125, 211, 252, 0.55)';
      ctx.beginPath(); ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2); ctx.fill();
    }
  }
}
