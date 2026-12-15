import { useRef, useState } from 'react';

const TimelineZoomArea = ({ children, viewWindow, setViewWindow, globalRange }) => {
  const containerRef = useRef(null);
  const [dragStart, setDragStart] = useState(null);
  const [dragCurrent, setDragCurrent] = useState(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleContextMenu = (e) => {
    e.preventDefault(); 
  };

  const handleMouseDown = (e) => {
    if (e.button !== 2) return; // Only trigger on right click
    const rect = containerRef.current.getBoundingClientRect();
    const x = e.clientX - rect.left;
    setDragStart(x);
    setDragCurrent(x);
    setIsDragging(true);
  };

  const handleMouseMove = (e) => {
    if (!isDragging) return;
    const rect = containerRef.current.getBoundingClientRect();
    let x = e.clientX - rect.left;
    x = Math.max(0, Math.min(x, rect.width));
    setDragCurrent(x);
  };

  const finalizeDrag = (from, to) => {
    // Ignore accidental clicks
    if (Math.abs(from - to) < 10) return;

    const rect = containerRef.current.getBoundingClientRect();
    const minX = Math.min(from, to);
    const maxX = Math.max(from, to);

    const pctStart = minX / rect.width;
    const pctEnd = maxX / rect.width;

    const currentSpan = viewWindow[1] - viewWindow[0];
    const newZ0 = viewWindow[0] + (pctStart * currentSpan);
    const newZ1 = viewWindow[0] + (pctEnd * currentSpan);

    setViewWindow([newZ0, newZ1]);
  };

  const handleMouseUp = () => {
    if (!isDragging) return;
    setIsDragging(false);
    finalizeDrag(dragStart, dragCurrent);
  };

  // Touch alternative to right-drag zoom: a horizontal touch drag selects
  // the zoom range (touchAction pan-y keeps vertical page scroll working).
  // Mouse paths above stay untouched (pointer handlers gate on touch).
  const handlePointerDown = (e) => {
    if (e.pointerType !== 'touch' || !containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const x = e.clientX - rect.left;
    setDragStart(x);
    setDragCurrent(x);
    setIsDragging(true);
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* noop */ }
  };

  const handlePointerMove = (e) => {
    if (e.pointerType !== 'touch' || !isDragging || !containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    let x = e.clientX - rect.left;
    x = Math.max(0, Math.min(x, rect.width));
    setDragCurrent(x);
  };

  const handlePointerUp = (e) => {
    if (e.pointerType !== 'touch') return;
    handleMouseUp();
  };

  const handlePointerCancel = (e) => {
    if (e.pointerType !== 'touch') return;
    setIsDragging(false);
  };

  const handleDoubleClick = () => {
      if (globalRange) {
          setViewWindow(globalRange);
      }
  };

  return (
    <div 
      ref={containerRef}
      onMouseDown={handleMouseDown}
      onMouseMove={handleMouseMove}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseUp}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={handlePointerCancel}
      onContextMenu={handleContextMenu}
      onDoubleClick={handleDoubleClick}
      style={{ 
          position: 'relative', 
          width: '100%', 
          height: '100%', 
          cursor: isDragging ? 'col-resize' : 'crosshair',
          display: 'flex',
          flexDirection: 'column',
          flex: 1,
          minHeight: 0,
          touchAction: 'pan-y'
      }}
    >
      {children}
      {isDragging && (
        <div style={{
          position: 'absolute',
          top: 0,
          bottom: 0,
          left: Math.min(dragStart, dragCurrent),
          width: Math.abs(dragStart - dragCurrent),
          backgroundColor: 'rgba(6, 182, 212, 0.2)',
          borderLeft: '1px solid var(--accent)',
          borderRight: '1px solid var(--accent)',
          pointerEvents: 'none',
          zIndex: 9999
        }} />
      )}
    </div>
  );
};

export default TimelineZoomArea;
