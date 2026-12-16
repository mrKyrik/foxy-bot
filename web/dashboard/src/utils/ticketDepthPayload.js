// Ticket depth save payload (pure, testable).
//
// Blank numeric fields mean "keep the stored value": they are omitted
// from the payload entirely (the API/DB layer leaves omitted fields
// untouched) instead of being coerced to 0. An explicit "0" is kept
// as 0, which is how the user actually switches a field off.

export function parseDepthHours(value) {
  if (value === null || value === undefined) return null;
  const text = String(value).trim();
  if (text === '') return null;
  const parsed = parseInt(text, 10);
  return Number.isNaN(parsed) ? null : parsed;
}

export function buildTicketDepthPayload(depth = {}) {
  const payload = { rating_enabled: Boolean(depth.rating_enabled) };
  for (const field of ['reminder_hours', 'autoclose_hours', 'autoclose_grace_hours']) {
    const parsed = parseDepthHours(depth[field]);
    if (parsed !== null) payload[field] = parsed;
  }
  return payload;
}

// Grace is inert while auto-close is off: an explicit 0 in the
// auto-close field disables the grace input. A blank auto-close
// field is not treated as 0 (its stored value is being kept).
export function isAutocloseOff(value) {
  return parseDepthHours(value) === 0;
}
