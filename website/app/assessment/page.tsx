import Assessment from './assessment';
import Link from 'next/link';
import styles from '../site.module.css';
import { collectionMode } from '../../server/collection';

export const metadata = { title: '研究说明与作答 · AI Persona' };
export const dynamic = 'force-dynamic';

export default function AssessmentPage() {
  const mode = collectionMode();
  if (mode?.source === 'research') return <Assessment consentVersion={mode.consentVersion} researchConsent={mode.consent} />;
  if (process.env.NODE_ENV === 'development') return <Assessment consentVersion={mode?.consentVersion} />;

  return (
    <main className={`${styles.panel} ${styles.consentPanel}`}>
      <p className={styles.kicker}>AI Persona 研究</p>
      <h1>研究说明与知情同意</h1>
      <p>本研究面向在校大学生，旨在了解生成式 AI 使用倾向与情境判断表现，并检验问卷的测量质量。</p>
      <p className={styles.notice}>测评暂未开放参与。开放后，请先阅读完整的研究说明，再决定是否参加。</p>
      <Link className={styles.secondary} href="/">返回首页</Link>
    </main>
  );
}
