import Link from 'next/link';
import styles from './site.module.css';

export default function Home() {
  return (
    <main className={styles.hero}>
      <section>
        <p className={styles.kicker}>大学生生成式 AI 使用研究</p>
        <h1>你如何与 AI<br />一起思考？</h1>
        <p>从协作、信息核验到使用边界，回顾你使用生成式 AI 的方式，并在五个实际情境中作出选择。</p>
        <Link className={styles.primary} href="/assessment">阅读研究说明 →</Link>
      </section>
      <div className={styles.instrument}>
        <div className={styles.orbit} aria-hidden="true"><i /><i /><i /><b /></div>
        <p>29 道题 <span>24 道使用倾向 · 5 道情境判断</span></p>
      </div>
    </main>
  );
}
