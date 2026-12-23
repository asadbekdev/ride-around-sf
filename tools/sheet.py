"""Puts pictures side by side: .venv/bin/python tools/sheet.py out.jpg cols width a.png b.png ..."""
import sys; from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); P = [Image.open(p).convert('RGB') for p in sys.argv[4:]]; P = [p.resize((w, round(p.height * w / p.width)), Image.LANCZOS) for p in P]; h = max(p.height for p in P)
S = Image.new('RGB', (cols * w, -(-len(P) // cols) * h)); [S.paste(p, (k % cols * w, k // cols * h)) for k, p in enumerate(P)]; S.save(out, quality=88)
