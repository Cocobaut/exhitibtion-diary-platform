import { f } from './rng';

// Đường SVG dùng chung giữa các component phòng (tách khỏi file .jsx để Fast Refresh hoạt động)
export function poly(pts) {
  return "M" + pts.map(([x, y]) => `${f(x)} ${f(y)}`).join(" L");
}

export const leafPath = (l, w) =>
  `M0 0 Q${f(l * 0.45)} ${f(-w)} ${f(l)} 0 Q${f(l * 0.45)} ${f(w)} 0 0Z`;
