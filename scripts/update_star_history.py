"""Refresh the README's date-limited star chart using GitHub's authenticated CLI."""
import json
import math
import subprocess
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
REPO = 'hfwang2001/PhysCapBench'
START = date(2026, 11, 24)
TZ = ZoneInfo('Asia/Shanghai')


def series(timestamps, today):
    counts = Counter(datetime.fromisoformat(t.replace('Z', '+00:00')).astimezone(TZ).date() for t in timestamps)
    cumulative = sum(n for d, n in counts.items() if d < START)
    points = []
    day = START
    while day <= today:
        cumulative += counts[day]
        points.append((day, cumulative))
        day += timedelta(days=1)
    return points


def svg(points, dark):
    bg, ink, muted, grid = ('#0d1117', '#f0f6fc', '#9198a1', '#30363d') if dark else ('#ffffff', '#1f2328', '#656d76', '#d8dee4')
    accent = '#ed9148'
    left, right, top, bottom = 80, 830, 100, 370
    highest = max(n for _, n in points)
    step = max(1, 10 ** math.floor(math.log10(max(1, highest / 4))))
    while highest / step > 5:
        step *= 2
    maximum = max(step, math.ceil(highest / step) * step)
    span = max(1, (points[-1][0] - START).days)
    def x(d): return left + (d - START).days / span * (right - left)
    def y(n): return bottom - n / maximum * (bottom - top)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="460" viewBox="0 0 900 460" role="img" aria-labelledby="title desc">', '<title id="title">PhysCapBench Star History</title>', f'<desc id="desc">Cumulative currently retained stars from {START} through {points[-1][0]}. Latest: {points[-1][1]} stars.</desc>', f'<rect width="900" height="460" rx="12" fill="{bg}"/>', '<g font-family="Arial, Helvetica, sans-serif">']
    def text(tx, ty, value, size=13, color=None, anchor='start'):
        out.append(f'<text x="{tx:.2f}" y="{ty:.2f}" font-size="{size}" fill="{color or ink}" text-anchor="{anchor}">{value}</text>')
    text(450, 38, 'Star History', 24, anchor='middle')
    text(450, 65, REPO, 14, muted, 'middle')
    for n in range(0, maximum + 1, step):
        out.append(f'<path d="M{left} {y(n):.2f}H{right}" stroke="{grid}" stroke-width="1"/>')
        text(left-14, y(n)+4, n, color=muted, anchor='end')
    tick_days = sorted({round(span * i / 4) for i in range(5)})
    for offset in tick_days:
        d = START + timedelta(days=offset)
        text(x(d), bottom+26, d.strftime('%b %d'), color=muted, anchor='middle')
    coords = ' '.join(f'{x(d):.2f},{y(n):.2f}' for d,n in points)
    out.append(f'<polyline points="{coords}" fill="none" stroke="{accent}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    for d,n in points:
        out.append(f'<circle cx="{x(d):.2f}" cy="{y(n):.2f}" r="3" fill="{accent}"/>')
    text(right, max(top-12, y(points[-1][1])-12), f'{points[-1][1]} stars', 15, accent, 'end')
    text(450, 421, 'Date (Asia/Shanghai)', 13, muted, 'middle')
    text(left, 445, f'From {START} · Updated {points[-1][0]}', 11, muted)
    text(right, 445, 'GitHub stargazer history', 11, muted, 'end')
    out.append('</g></svg>')
    return '\n'.join(out)+'\n'


def main():
    # Only timestamps leave gh; identities are neither saved nor published.
    output = subprocess.check_output(['gh', 'api', '--paginate', '-H', 'Accept: application/vnd.github.star+json', f'repos/{REPO}/stargazers?per_page=100', '--jq', '.[].starred_at'], text=True)
    timestamps = output.splitlines()
    if any(not t or t == 'null' for t in timestamps):
        raise ValueError('GitHub did not return star timestamps')
    points = series(timestamps, datetime.now(TZ).date())
    target = ROOT/'assets/star-history'
    target.mkdir(parents=True, exist_ok=True)
    for theme in ('light', 'dark'):
        (target/f'{theme}.svg').write_text(svg(points, theme == 'dark'))
    (target/'data.json').write_text(json.dumps({'repository': REPO, 'start_date': str(START), 'timezone': str(TZ), 'meaning': 'Cumulative currently retained stars by starring date; stars before the displayed range are included in the baseline.', 'points': [{'date': str(d), 'stars': n} for d,n in points]}, indent=2)+'\n')
    print(f'Updated {len(points)} daily points from {START}: {points[-1][1]} stars')


if __name__ == '__main__':
    main()
