const MASK = '[REDACTED]';
const SENSITIVE_KEY = /pass(word)?|pwd|token|secret|cookie|authorization|session|api[_-]?key/i;
const SENSITIVE_PAIR =
  /(pass(?:word)?|pwd|token|secret|cookie|authorization|session(?:id)?|api[_-]?key)(\s*[=:]\s*)([^\s&;,"']+)/gi;

// 화면 표시용 마스킹이에요. Backend에서 하는 정제를 대신하지 않아요.
export function maskSensitive(value) {
  if (Array.isArray(value)) return value.map(maskSensitive);
  if (value && typeof value === 'object') {
    return Object.fromEntries(
      Object.entries(value).map(([k, v]) => [k, SENSITIVE_KEY.test(k) ? MASK : maskSensitive(v)])
    );
  }
  if (typeof value === 'string') {
    return value.replace(SENSITIVE_PAIR, `$1$2${MASK}`);
  }
  return value;
}