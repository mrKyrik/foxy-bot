// Send-time template variables for custom commands.
//
// Mirror of core/custom_commands.py: TEMPLATE_VARIABLES and
// render_response_text (substitute -> sanitise @everyone/@here ->
// truncate to the 2000-char cap). The bot substitutes real values at
// send time; the page preview substitutes these sample values so the
// preview matches the bot's rendering shape. Unknown placeholders
// stay literal in both implementations.
export const MAX_RESPONSE_CHARS = 2000;

export const TEMPLATE_VARIABLES = ['user', 'username', 'server', 'channel', 'args'];

export const SAMPLE_TEMPLATE_VALUES = {
  user: '@sample-member',
  username: 'sample-member',
  server: 'Sample Server',
  channel: '#general',
  args: 'your text',
};

const TEMPLATE_RE = /\{(user|username|server|channel|args)\}/g;

export function substituteTemplateVariables(text, values = SAMPLE_TEMPLATE_VALUES) {
  return String(text || '').replace(TEMPLATE_RE, (match, name) => (
    values && values[name] !== undefined && values[name] !== null ? String(values[name]) : match
  ));
}

// Mirror of sanitise_response: @everyone/@here can never mass-ping.
export function sanitiseForPreview(text) {
  return String(text || '').replace(/@(everyone|here)/gi, '@\u200b$1');
}

// Mirror of render_response_text: substitute, sanitise, then cap.
export function renderPreviewText(text, values = SAMPLE_TEMPLATE_VALUES) {
  const rendered = sanitiseForPreview(substituteTemplateVariables(text, values));
  return rendered.length > MAX_RESPONSE_CHARS ? rendered.slice(0, MAX_RESPONSE_CHARS) : rendered;
}
