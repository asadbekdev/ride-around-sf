"""Folds and stains that repeat, for all cloth of the camps (own work): red, green = slope of the folds, blue = stains.  .venv/bin/python tools/camps/cloth.py"""
import os, numpy as np
from PIL import Image
N = 256; g = np.random.default_rng(12); f = np.fft.fftfreq(N) * N; fx, fy = np.meshgrid(f, f)
def noise(lo, hi, sx=1., sy=1.): r = np.hypot(fx * sx, fy * sy); s = np.fft.ifft2(np.fft.fft2(g.normal(size=(N, N))) * np.exp(-((np.log(np.maximum(r, .01)) - np.log((lo * hi) ** .5)) / np.log(hi / lo)) ** 2 * 3) * (r > 0)).real; return s / s.std()
# creases: where soft shapes change sign the cloth is bent sharply; long folds pulled one way
h = 2.4 * noise(1.5, 4, 1, .45) - 1.5 * np.abs(noise(2, 6, 1, .6)) - .85 * np.abs(noise(5, 12, .8, 1)) - .42 * np.abs(noise(10, 26)) + .12 * noise(30, 70)
dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; k = np.percentile(np.hypot(dx, dy), 98); st = .55 * noise(1.5, 5) + .35 * noise(6, 16) + .2 * noise(20, 60)
px = np.stack([np.clip(.5 + dx / k / 2, 0, 1), np.clip(.5 + dy / k / 2, 0, 1), np.clip(.5 + st / 4, 0, 1)], -1); out = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'camps', 'cloth.webp'); Image.fromarray((np.round(px * 63) / 63 * 255).astype(np.uint8)).save(out, lossless=True, quality=100, method=6); print(os.path.getsize(out), 'bytes')
