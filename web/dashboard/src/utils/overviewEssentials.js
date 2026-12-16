// Overview essentials summary, derived only from payloads Overview already
// loads: GET /settings/{guild} (channels + language, same contract as
// SettingsPage) and GET /settings/welcome/{guild} (enabled + channel_id).
// No new endpoint, nothing invented: a failed welcome fetch stays null
// (= unverified), matching the previous setup-card semantics.

export const ESSENTIAL_LINKS = {
  welcome: '/logs/settings#settings-section-welcome',
  language: '/logs/settings#settings-section-language',
  logs: '/logs/settings#settings-section-log-switches',
};

export function countLogChannels(channels) {
  return Object.values(channels || {}).filter(
    (v) => v !== null && v !== undefined && String(v).trim() !== '',
  ).length;
}

export function summarizeEssentials({ channels, language, welcome } = {}) {
  const logChannelCount = countLogChannels(channels);
  const welcomeChannelId = welcome?.channel_id ? String(welcome.channel_id) : '';
  const welcomeSet = welcome ? Boolean(welcome.enabled) : null;
  const languageCode = language ? String(language) : '';
  const languageSet = Boolean(languageCode);
  return {
    logChannelCount,
    logChannelsConfigured: logChannelCount > 0,
    welcomeSet,
    welcomeChannelId,
    languageCode,
    languageSet,
    allSet: logChannelCount > 0 && languageSet && welcomeSet === true,
  };
}
