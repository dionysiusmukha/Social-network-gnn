const palette = [
  "#0ea5a4",
  "#e11d48",
  "#4f46e5",
  "#f59e0b",
  "#16a34a",
  "#db2777",
  "#2563eb",
  "#ea580c",
  "#7c3aed",
  "#0891b2",
];

export function avatarStyle(seed = "") {
  const value = String(seed);
  let hash = 0;

  for (let index = 0; index < value.length; index += 1) {
    hash = value.charCodeAt(index) + ((hash << 5) - hash);
  }

  const color = palette[Math.abs(hash) % palette.length];

  return {
    background: color,
  };
}
