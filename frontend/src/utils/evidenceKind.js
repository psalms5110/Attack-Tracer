// evidence_kind from the contract. Anything else is "unknown" (null) and must
// never be drawn like an observed relationship (ui-naming.md 6장).
const KINDS = ['observed', 'inferred'];

export const normalizeEvidenceKind = (kind) => {
  const key = typeof kind === 'string' ? kind.trim().toLowerCase() : null;
  return key !== null && KINDS.includes(key) ? key : null;
};
