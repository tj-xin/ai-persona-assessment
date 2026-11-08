import type { CSSProperties } from 'react';
import type { Axis } from './axes';
import styles from './result.module.css';

export default function AxisList({ axes }: { axes: Axis[] }) {
  return (
    <ul className={styles.axes}>
      {axes.map(({ title, left, right, color, offset }, index) => {
        const position = 50 + offset * 50;
        const graphic = {
          '--axis-color': color,
          '--axis-start': Math.min(50, position) + '%',
          '--axis-length': Math.abs(position - 50) + '%',
          '--axis-position': position + '%',
          '--axis-delay': 140 * index + 'ms',
          '--axis-origin': offset < 0 ? 'right' : 'left',
        } as CSSProperties;
        return (
          <li key={title}>
            <strong>{title}</strong>
            <div className={styles.track} style={graphic} aria-hidden="true">
              <i className={styles.center} /><i className={styles.fill} /><i className={styles.marker} />
            </div>
            <div className={styles.axisLabels} aria-hidden="true"><span>{left}</span><span>{right}</span></div>
            <span className={styles.srOnly}>{offset === 0 ? '居中' : offset < 0 ? left : right}</span>
          </li>
        );
      })}
    </ul>
  );
}
