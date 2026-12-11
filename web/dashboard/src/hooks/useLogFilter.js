import { useMemo, useRef } from 'react';
import { parseTimestamp } from '../utils/time';

export const useLogFilter = (logs, { 
    typeFilter, 
    eventMatcher, 
    selectedEvents, 
    selectedTags, 
    reducer 
}) => {
    // Keep function references stable so zoom/pan re-renders don't re-trigger heavy filtering
    const typeFilterRef = useRef(typeFilter);
    // eslint-disable-next-line react-hooks/refs -- latest-ref deseni bilincli (yorumlara bakin)
    typeFilterRef.current = typeFilter;

    const eventMatcherRef = useRef(eventMatcher);
    // eslint-disable-next-line react-hooks/refs -- latest-ref deseni bilincli (yorumlara bakin)
    eventMatcherRef.current = eventMatcher;

    const reducerRef = useRef(reducer);
    // eslint-disable-next-line react-hooks/refs -- latest-ref deseni bilincli (yorumlara bakin)
    reducerRef.current = reducer;

    const eventsKey = Array.isArray(selectedEvents) ? selectedEvents.join(',') : '';
    const tagsKey = Array.isArray(selectedTags) ? selectedTags.map(t => `${t.type}:${t.id}`).join(',') : '';

    return useMemo(() => {
        let earliest = Number.MAX_SAFE_INTEGER;
        let latest = 0;

        const currentLogs = Array.isArray(logs) ? logs : [];
        const sortedLogs = [...currentLogs].sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));

        const filteredLogs = [];

        // eslint-disable-next-line react-hooks/refs -- latest-ref deseni bilincli (yorumlara bakin)
        sortedLogs.forEach(log => {
            const type = log.event_type;

            // 1. Type filter
            if (typeFilterRef.current && !typeFilterRef.current(log, type)) return;

            // 2. Event Matcher
            if (selectedEvents && selectedEvents.length > 0 && eventMatcherRef.current) {
                if (!eventMatcherRef.current(log, type, selectedEvents)) return;
            }

            // 3. Tags check
            if (selectedTags && selectedTags.length > 0) {
                const isMatch = selectedTags.some(tag => {
                    if (tag.type === 'user') return tag.id === log.user_id || tag.id === log.admin_id || tag.id === log.inviter_id;
                    if (tag.type === 'channel') return tag.id === log.channel_id;
                    if (tag.type === 'role') return tag.id === log.role_id || tag.id === log.channel_id || (log.details && log.details.includes(tag.name));
                    if (tag.type === 'category') return tag.id === log.category_id;
                    return false;
                });
                if (!isMatch) return;
            }

            const ts = parseTimestamp(log.timestamp);
            log.ts = ts;
            if (ts < earliest) earliest = ts;
            if (ts > latest) latest = ts;

            filteredLogs.push(log);
        });

        // 4. Reduce to categories or nested objects
        // eslint-disable-next-line react-hooks/refs -- latest-ref deseni bilincli (yorumlara bakin)
        const parsed = reducerRef.current ? reducerRef.current(filteredLogs) : filteredLogs;

        return { parsed, earliest, latest, filteredLogs };
    }, [logs, eventsKey, tagsKey]);
};
