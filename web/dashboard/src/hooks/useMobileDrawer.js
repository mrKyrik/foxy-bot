import { useEffect, useRef } from 'react';

/**
 * Mobile drawer (<=860px, index.css) viewport cleanup + scroll lock.
 *
 * - Resize/orientation crossing the 860px breakpoint: when the viewport
 *   leaves the drawer band while the drawer is open, close it. Closing
 *   flips `open` to false, which releases the useModalDialog focus trap
 *   (its effect cleanup removes the Tab trap) and removes the scroll
 *   lock below. Without this the trap stayed armed on desktop where
 *   the backdrop/toggle are display:none (P25 F7).
 * - While open on mobile, lock background scrolling: body and the
 *   .main-content scroller get overflow:hidden (saved/restored), so a
 *   swipe on the backdrop cannot scroll the page behind the drawer.
 */
export function useMobileDrawer(open, onClose) {
  const onCloseRef = useRef(onClose);
  useEffect(() => { onCloseRef.current = onClose; });

  useEffect(() => {
    if (!open) return undefined;
    const mq = window.matchMedia('(max-width: 860px)');
    const onChange = (e) => {
      if (!e.matches) onCloseRef.current?.();
    };
    if (!mq.matches) {
      onCloseRef.current?.();
      return undefined;
    }
    mq.addEventListener?.('change', onChange);
    return () => mq.removeEventListener?.('change', onChange);
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    const prevBodyOverflow = document.body.style.overflow;
    const main = document.getElementById('main-content');
    const prevMainOverflow = main ? main.style.overflow : '';
    document.body.style.overflow = 'hidden';
    if (main) main.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = prevBodyOverflow;
      if (main) main.style.overflow = prevMainOverflow;
    };
  }, [open]);
}

export default useMobileDrawer;
