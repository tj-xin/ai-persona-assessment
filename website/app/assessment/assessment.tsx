'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import bank from '../../data/questionnaire.json';
import styles from '../site.module.css';

type Answer = number | null | string;
const questions = bank.questions;
const scale = bank.scale.map((label, index) => ({ label, value: 5 - index }));

export default function Assessment() {
  const [consent, setConsent] = useState(false);
  const [step, setStep] = useState<'consent' | 'questions' | 'review'>('consent');
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Partial<Record<string, Answer>>>({});
  const heading = useRef<HTMLHeadingElement>(null);
  const question = questions[index];
  const isScale = question.kind === 'scale';
  const answered = Object.hasOwn(answers, question.id);
  const count = Object.keys(answers).length;

  useEffect(() => {
    window.scrollTo(0, 0);
    heading.current?.focus({ preventScroll: true });
  }, [step, index]);

  function select(value: Answer) {
    setAnswers((current) => ({ ...current, [question.id]: value }));
  }

  function next() {
    if (!answered) return;
    if (index < questions.length - 1) setIndex(index + 1);
    else if (count === questions.length) setStep('review');
  }

  if (step === 'consent') {
    return (
      <main className={styles.panel}>
        <p className={styles.kicker}>参与前请阅读</p>
        <h1 ref={heading} tabIndex={-1}>研究说明与知情同意</h1>
        <p>本研究面向在校大学生，旨在了解生成式 AI 使用倾向与情境判断表现，并检验问卷的测量质量。</p>
        <p>正式施测计划收集 29 道题的答案，用于研究分析，原则上无需提供姓名、学号或手机号。参与自愿，作答期间可随时关闭页面退出。</p>
        <p className={styles.notice}>当前是本地预览。答案只在本次页面中暂存，刷新或离开后清除。正式施测的研究联系信息和数据使用说明将在上线前确认。</p>
        <label className={styles.consent}>
          <input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
          我已阅读上述说明，自愿开始试答。
        </label>
        <nav className={styles.actions} aria-label="参与选择">
          <Link href="/" className={styles.secondary}>返回首页</Link>
          <button className={styles.primary} disabled={!consent} onClick={() => setStep('questions')}>开始作答</button>
        </nav>
      </main>
    );
  }

  if (step === 'review') {
    const incompleteDimension = [0, 8, 16].some((start) =>
      questions.slice(start, start + 8).filter(({ id }) => typeof answers[id] === 'number').length < 7,
    );
    return (
      <main className={styles.panel}>
        <p className={styles.kicker}>本地预览</p>
        <h1 ref={heading} tabIndex={-1}>已完成 29 道题</h1>
        <p>你可以返回检查答案。本次试答仅保留在当前页面中。</p>
        {incompleteDimension && <p className={styles.notice}>至少有一组量表的有效作答少于 7 题，正式测评时无法生成完整画像。你可以返回检查，并按实际情况保留“不适用”。</p>}
        <nav className={styles.actions} aria-label="完成选项">
          <button className={styles.secondary} onClick={() => setStep('questions')}>返回检查</button>
          <Link className={styles.primary} href="/">结束试答</Link>
        </nav>
      </main>
    );
  }

  return (
    <main className={styles.panel}>
      <div className={styles.progressLabel}>
        <span>第 {index + 1} / {questions.length} 题</span>
        <span>已作答 {count} 题</span>
      </div>
      <progress className={styles.progress} aria-label="已作答题数" value={count} max={questions.length} />
      <p className={styles.kicker}>{isScale ? '使用倾向' : '情境判断'} · {question.id}</p>
      <h1 id="question-heading" ref={heading} tabIndex={-1}>{question.title ?? question.stem[0]}</h1>
      <p>{isScale ? bank.scaleInstruction : bank.situationInstruction}</p>
      {!isScale && question.stem.map((paragraph) => <p className={styles.scenario} key={paragraph}>{paragraph.split('**').map((part, index) => index % 2 ? <strong key={index}>{part}</strong> : part)}</p>)}
      <fieldset className={styles.choices} aria-labelledby="question-heading" key={question.id}>
        <div className={isScale ? styles.scale : styles.options}>
          {isScale ? scale.map(({ label, value }) => (
            <label className={styles.scaleChoice} key={value} data-value={value}>
              <input type="radio" name={question.id} checked={answers[question.id] === value} onChange={() => select(value)} />
              <span className={styles.circle} aria-hidden="true" />
              <span>{label}</span>
            </label>
          )) : question.options.map(({ key, text }) => (
            <label className={styles.option} key={key}>
              <input type="radio" name={question.id} checked={answers[question.id] === key} onChange={() => select(key)} />
              <span><strong>{key}.</strong> {text}</span>
            </label>
          ))}
        </div>
        {isScale && <label className={styles.notApplicable}>
          <input type="radio" name={question.id} checked={answers[question.id] === null} onChange={() => select(null)} />
          <span>不适用 <small>· 没有相应经历或无法判断</small></span>
        </label>}
      </fieldset>
      <nav className={styles.actions} aria-label="题目导航">
        {index === 0 ? <button className={styles.secondary} onClick={() => setStep('consent')}>研究说明</button> :
          <button className={styles.secondary} onClick={() => setIndex(index - 1)}>上一题</button>}
        <button className={styles.primary} disabled={!answered} onClick={next}>
          {index === questions.length - 1 ? '查看试答状态' : '下一题'}
        </button>
      </nav>
    </main>
  );
}
