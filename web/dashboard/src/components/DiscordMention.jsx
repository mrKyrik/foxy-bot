import React, { useContext } from 'react';
import { GuildContext } from '../GuildContext';
import { useLocale } from '../i18n/LocaleContext.jsx';

const DiscordMention = ({ text }) => {
  const ctx = useContext(GuildContext);
  const channelMap = ctx?.channelMap || {};
  const roleMap = ctx?.roleMap || {};
  const { t } = useLocale();

  if (!text) return null;

  const mentionRegex = /<(@!|@&|@|#)(\d+)>/g;

  const parts = [];
  let lastIndex = 0;
  let match;

  while ((match = mentionRegex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.substring(lastIndex, match.index));
    }

    const type = match[1];
    const id = match[2];

    let label;
    let bgColor = 'rgba(17,21,8,0.07)';
    let color = 'var(--text-primary)';
    let border = '1px dashed rgba(17,21,8,0.25)';

    if (type === '#') {
      const name = channelMap[String(id)];
      label = name ? `#${name}` : t('logs.mention.deleted_channel');
      bgColor = '#eef3dd';
      color = '#111508';
    } else if (type === '@&') {
      const name = roleMap[String(id)];
      label = name ? `@${name}` : t('logs.mention.deleted_role');
      bgColor = 'rgba(77,124,15,0.12)';
      color = '#4D7C0F';
    } else {
      label = t('logs.mention.unknown_user', { prefix: id.slice(0,4) });
    }

    parts.push(
      <span key={match.index} style={{
        background: bgColor,
        color: color,
        border: border,
        padding: '2px 6px',
        borderRadius: '2px',
        fontSize: '0.9em',
        fontWeight: '600',
        fontFamily: 'var(--font-mono)',
        whiteSpace: 'nowrap'
      }} title={id}>
        {label}
      </span>
    );

    lastIndex = mentionRegex.lastIndex;
  }

  if (lastIndex < text.length) {
    parts.push(text.substring(lastIndex));
  }

  return (
    <div style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word', overflowWrap: 'anywhere', display: 'inline' }}>
      {parts.map((part, i) => {
        if (typeof part === 'string') {
          return <React.Fragment key={i}>{part}</React.Fragment>;
        }
        return part;
      })}
    </div>
  );
};

export default DiscordMention;
