// Placeholder fills for the Custom Texts welcome preview mock.
// This MUST mirror the bot render site exactly
// (core/onboarding.py build_welcome_embed / Events/onboarding.py ping):
//   tour.welcome_title    {member}, {guild} filled; {mention} stays literal
//   tour.welcome_body     {member}, {guild}, {mention} filled
//                         (override, legacy welcome_message and the
//                         locale default all fill at the render site)
//   tour.welcome_guidance no placeholders filled (appended verbatim)
//   tour.footer_private   no placeholders filled (verbatim)
//   events.welcome_ping   {mention} filled only
// The preview never fills a placeholder the bot would leave literal.
export const WELCOME_PREVIEW_SAMPLES = {
  member: '@ÖrnekÜye',
  guild: 'SunucuAdı',
  mention: '@ÖrnekÜye',
};

const FILLED_PLACEHOLDERS = {
  'tour.welcome_title': ['member', 'guild'],
  'tour.welcome_body': ['member', 'guild', 'mention'],
  'tour.welcome_guidance': [],
  'tour.footer_private': [],
  'events.welcome_ping': ['mention'],
};

export function fillWelcomePlaceholders(text, key) {
  if (typeof text !== 'string' || !text) return text || '';
  const names = FILLED_PLACEHOLDERS[key] || [];
  let out = text;
  for (const name of names) {
    out = out.split(`{${name}}`).join(WELCOME_PREVIEW_SAMPLES[name]);
  }
  return out;
}
