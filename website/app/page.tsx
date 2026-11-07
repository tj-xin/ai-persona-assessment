import Link from 'next/link';
import PersonaParticles from './persona-particles';
import styles from './site.module.css';

export default function Home() {
  return (
    <main className={styles.hero}>
      <PersonaParticles />
      <section className={styles.heroCopy}>
        <p className={styles.kicker}>探索你的 AI 使用风格</p>
        <h1><b>你如何与 AI</b> <span>一起思考？</span></h1>
        <p className={styles.lede}>通过 29 道题，回顾你如何与生成式 AI 协作、核验信息，并在不同情境中作出判断。</p>
        <Link className={styles.primary} href="/assessment">开启测评 <span aria-hidden="true">↗</span></Link>
      </section>
    </main>
  );
}
