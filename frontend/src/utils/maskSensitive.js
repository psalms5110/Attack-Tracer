const MASK = '[REDACTED]';
const SENSITIVE_KEY = /pass(word)?|pwd|token|secret|cookie|authorization|session|api[_-]?key/i;
const SENSITIVE_PAIR =
  /(pass(?:word)?|pwd|token|secret|cookie|authorization|session(?:id)?|api[_-]?key)(\s*[=:]\s*)([^\s&;,"']+)/gi;
const SENSITIVE_HEADER = /^(\s*(?:authorization|cookie|set-cookie)\s*:\s*)[^\r\n]+/gim;

// Presentation-only defense in depth. Backend must sanitize before returning
// any evidence to the browser; this helper is not a substitute for access
// control, storage redaction, or security review.
export function maskSensitive(value) {
  if (Array.isArray(value)) return value.map(maskSensitive);

  if (value && typeof value === 'object') {
    return Object.fromEntries(
      Object.entries(value).map(([key, item]) => [
        key,
        SENSITIVE_KEY.test(key) ? MASK : maskSensitive(item),
      ]),
    );
  }

  if (typeof value === 'string') {
    // Suricata/raw evidence can arrive as a serialized JSON *string*.
    // Plain text "key=value" replacement misses JSON's quoted key syntax.
    // Parse valid objects/arrays and recursively redact their field names.
    const trimmed = value.trim();
    if ((trimmed.startsWith('{') && trimmed.endsWith('}')) ||
        (trimmed.startsWith('[') && trimmed.endsWith(']'))) {
      try {
        const parsed = JSON.parse(value);
        if (parsed && typeof parsed === 'object') {
          return JSON.stringify(maskSensitive(parsed), null, 2);
        }
      } catch {
        // Incomplete/non-JSON log text uses the conservative pair masker below.
      }
    }
    return value.replace(SENSITIVE_HEADER, `$1${MASK}`).replace(SENSITIVE_PAIR, `$1$2${MASK}`);
  }

  return value;
}
