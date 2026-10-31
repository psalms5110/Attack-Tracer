// "web_attack_attempt" -> "Web Attack Attempt"
// 값이 없으면 null을 돌려줌.
export function formatLabel(value) {
  if (typeof value !== 'string' || value === '') return null;
  return value
    .split('_')
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(' ');
}