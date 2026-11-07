'use client';

import { useEffect, useRef, useState } from 'react';
import styles from './site.module.css';

export default function PersonaParticles() {
  const stage = useRef<HTMLDivElement>(null);
  const paused = useRef(false);
  const [isPaused, setPaused] = useState(false);
  const [live, setLive] = useState(false);

  useEffect(() => {
    const host = stage.current;
    if (!host) return;
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let cleanup: (() => void) | undefined;
    let generation = 0;

    function sync() {
      const current = ++generation;
      cleanup?.();
      cleanup = undefined;
      setLive(false);
      if (motion.matches) return;
      import('./particle-scene').then(({ mountParticles }) => {
        if (generation !== current || !host) return;
        cleanup = mountParticles(host, () => paused.current, () => setLive(false));
        setLive(true);
      }).catch(() => {
        // The CSS illustration remains visible when WebGL or the chunk is unavailable.
      });
    }

    const frame = requestAnimationFrame(sync);
    motion.addEventListener('change', sync);
    return () => {
      generation++;
      cancelAnimationFrame(frame);
      motion.removeEventListener('change', sync);
      cleanup?.();
    };
  }, []);

  return (
    <>
      <div className={styles.particleStage} ref={stage} aria-hidden="true" data-renderer={live ? 'webgl' : 'static'} />
      {live && <button className={styles.motionControl} type="button" onClick={() => {
        paused.current = !paused.current;
        setPaused(paused.current);
      }}>{isPaused ? '播放动效' : '暂停动效'}</button>}
    </>
  );
}
