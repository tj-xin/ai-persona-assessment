import { cookies } from 'next/headers';
import { notFound } from 'next/navigation';
import Link from 'next/link';
import type { CSSProperties, ReactNode } from 'react';
import { database } from '../../../server/database';
import { collectionMode } from '../../../server/collection';
import { readResultToken, resultKey } from '../../../server/result-token';
import { resultCookie } from '../../../server/submissions';
import { personaContent, type PersonaReport } from './persona-content';
import { buildAxes } from './axes';
import AxisList from './axis-list';
import ShareCard from './share-card';
import styles from './result.module.css';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';
export const metadata = { title: '你的 AI Persona 报告' };

function publicSiteUrl() {
  const configured = process.env.AI_PERSONA_PUBLIC_URL;
  if (!configured) return undefined;
  const url = URL.parse(configured);
  if (!url || url.protocol !== 'https:' || url.username || url.password || url.search || url.hash) return undefined;
  return url.href;
}

function Artwork({ visual }: { visual: PersonaReport['visual'] }) {
  const { sides, rotation, stretch } = visual;
  const shape = Array.from({ length: sides }, (_, index) => {
    const angle = (index * 360 / sides + rotation) * Math.PI / 180;
    return [150 + Math.cos(angle) * 110, 150 + Math.sin(angle) * 110 * stretch];
  }).map((point) => point.join(',')).join(' ');
  return (
    <div className={styles.artwork} aria-hidden="true">
      <svg viewBox="0 0 300 300" className={styles.shape}>
        {[0.62, 0.8, 1, 0.8, 0.62].map((scale, index) => (
          <polygon key={index} points={shape}
            transform={`translate(150 ${150 + (index - 2) * 21}) rotate(${(index - 2) * 12}) scale(${scale}) translate(-150 -150)`} />
        ))}
      </svg>
    </div>
  );
}

function Chapter({ number, title, children }: { number: string; title: string; children: ReactNode }) {
  return (
    <section className={styles.chapter} aria-labelledby={'chapter-' + number}>
      <p className={styles.index} aria-hidden="true">{number}</p>
      <h2 id={'chapter-' + number}>{title}</h2>
      {children}
    </section>
  );
}

export default async function ResultPage() {
  const mode = collectionMode();
  const token = (await cookies()).get(resultCookie)?.value;
  if (!mode || !token) notFound();
  const id = readResultToken(token, mode.source, resultKey(mode.source));
  if (!id) notFound();
  const { rows: [row] } = await database(mode.source).query<{ persona_code: string; d1: string; d2: string; d3: string }>(
    'SELECT persona_code, d1, d2, d3 FROM submissions WHERE id = $1 AND data_source = $2', [id, mode.source],
  );
  if (!row || !Object.hasOwn(personaContent, row.persona_code)) notFound();
  const report = personaContent[row.persona_code as keyof typeof personaContent];
  const axes = buildAxes([Number(row.d1), Number(row.d2), Number(row.d3)]);
  const palette = { '--report-accent': report.visual.accent, '--report-secondary': report.visual.secondary } as CSSProperties;

  return (
    <main className={styles.report} style={palette}>
      <section className={styles.hero} aria-labelledby="persona-name">
        <div>
          <p className={styles.index}>你的 AI Persona</p>
          <h1 id="persona-name">{report.name}</h1>
          <p className={styles.code}>{report.code}</p>
          <p className={styles.subtitle}>{report.subtitle}</p>
          <p className={styles.status}>{mode.source === 'research' ? '答卷已保存' : '本地模拟答卷已保存'}</p>
        </div>
        <Artwork visual={report.visual} />
      </section>
      <div className={styles.chapters}>
        <Chapter number="01" title="你的风格画像">{report.profile.map((p) => <p key={p}>{p}</p>)}</Chapter>
        <Chapter number="02" title="你的闪光点">{report.strengths.map((p) => <p key={p}>{p}</p>)}</Chapter>
        <Chapter number="03" title="你的三维使用倾向"><AxisList axes={axes} /></Chapter>
        <Chapter number="04" title="可能契合你的工作场景">{report.scenarios.map((p) => <p key={p}>{p}</p>)}</Chapter>
        <Chapter number="05" title="给你的小建议">{report.advice.map((p) => <p key={p}>{p}</p>)}</Chapter>
      </div>
      <section className={styles.quote} aria-labelledby="persona-quote">
        <h2 id="persona-quote">专属寄语</h2>
        <blockquote>{report.quote}</blockquote>
      </section>
      <ShareCard name={report.name} code={report.code} subtitle={report.subtitle} quote={report.quote}
        accent={report.visual.accent} secondary={report.visual.secondary} axes={axes} publicUrl={publicSiteUrl()} />
      <footer className={styles.footer}>
        <p>以上内容基于你的自我报告回答生成，用于了解 AI 使用倾向，不代表稳定人格、实际能力或职业适配结论。</p>
        <Link href="/">返回首页</Link>
      </footer>
    </main>
  );
}
