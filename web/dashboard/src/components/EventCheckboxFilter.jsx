import { motion } from 'framer-motion';
import { resolveGanttColor } from './ganttColors.js';

const EventCheckboxFilter = ({ options, selectedEvents, setSelectedEvents }) => {
  const toggleOption = (optValue) => {
    if (selectedEvents.includes(optValue)) {
      setSelectedEvents(selectedEvents.filter(e => e !== optValue));
    } else {
      setSelectedEvents([...selectedEvents, optValue]);
    }
  };

  return (
    <div style={{ 
        display: 'flex', 
        flexWrap: 'wrap', 
        gap: '12px', 
        marginBottom: '16px', 
        background: '#f2f6e4', 
        padding: '12px', 
        borderRadius: '12px',
        border: '1px dashed rgba(17,21,8,0.18)'
    }}>
      {options.map(opt => {
        const isSelected = selectedEvents.includes(opt.value);
        // Same resolver as LogGanttChart bars: legend dot === bar fill exactly.
        const dotColor = opt.color ? resolveGanttColor(opt.value, opt.color) : null;
        return (
          <motion.div
            key={opt.value}
            role="checkbox"
            aria-checked={isSelected}
            aria-label={opt.label}
            tabIndex={0}
            onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggleOption(opt.value); } }}
            onClick={() => toggleOption(opt.value)}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            style={{ 
              display: 'flex', 
              alignItems: 'center', 
              gap: '8px', 
              cursor: 'pointer', 
              fontSize: '0.9rem', 
              fontWeight: 500,
              color: isSelected ? 'var(--text-primary)' : 'var(--text-muted)',
              background: isSelected ? (dotColor ? `${dotColor}33` : 'rgba(17,21,8,0.1)') : 'rgba(17,21,8,0.02)',
              border: `1px solid ${isSelected ? (dotColor || 'var(--accent-blue)') : 'rgba(17,21,8,0.05)'}`,
              padding: '6px 14px',
              borderRadius: '20px',
              boxShadow: isSelected ? `0 0 10px ${dotColor ? dotColor + '40' : 'rgba(17,21,8,0.1)'}` : 'none',
              transition: 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)'
            }}
          >
             {dotColor && (
                 <div style={{
                     width:'10px', 
                     height:'10px', 
                     borderRadius:'50%', 
                     background: isSelected ? dotColor : 'rgba(17,21,8,0.2)', 
                     transition: 'background 0.2s ease',
                     boxShadow: isSelected ? `0 0 8px ${dotColor}` : 'none'
                 }}></div>
             )}
             {opt.label}
          </motion.div>
        );
      })}
    </div>
  );
};

export default EventCheckboxFilter;
