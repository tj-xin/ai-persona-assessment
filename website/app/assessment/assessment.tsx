'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import bank from '../../data/questionnaire.json';
import { scoreAssessment } from '../scoring';
import Report from './result/report';
import styles from '../site.module.css';

const scores = [5, 4, 3, 2, 1] as const;
const situationKeys = ['A', 'B', 'C', 'D'] as const;
type Answer = (typeof scores)[number] | (typeof situationKeys)[number];
const attentionQuestion = { id: 'AC01', kind: 'scale', title: '为了确认你正在认真阅读，请在本题中选择五点量表的中间选项。' };
const questions = [...bank.questions.slice(0, 16), attentionQuestion, ...bank.questions.slice(16)];
const scale = scores.map((value, index) => ({ label: bank.scale[index], value }));

export default function Assessment() {
  const [result, setResult] = useState<ReturnType<typeof scoreAssessment> | null>(null);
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
  }, [step, index, result]);

  function select(value: Answer) {
    setAnswers((current) => ({ ...current, [question.id]: value }));
  }

  if (result) return <Report result={result} />;

  function next() {
    if (!answered) return;
    if (index < questions.length - 1) setIndex(index + 1);
    else if (questions.every(({ id }) => Object.hasOwn(answers, id))) setStep('review');
  }

  if (step === 'consent') {
    return (
      <main className={`${styles.panel} ${styles.consentPanel}`}>
        <p className={styles.kicker}>AI Persona</p>
        <h1 ref={heading} tabIndex={-1}>测评体验说明</h1>
        <section className={styles.consentSection}>
          <p>共 30 道题，请根据实际情况选择最符合你的选项。你可以随时退出。</p>
          <p>结果由浏览器即时生成。本网站不收集、上传或保存答卷。刷新或离开页面后，需要重新作答。</p>
        </section>
        <label className={styles.consent}>
          <input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
          我已阅读上述说明。
        </label>
        <nav className={styles.actions} aria-label="参与选择">
          <Link href="/" className={styles.secondary}>返回首页</Link>
          <button className={styles.primary} disabled={!consent} onClick={() => setStep('questions')}>开始作答</button>
        </nav>
      </main>
    );
  }

  if (step === 'review') {
    return (
      <main className={styles.panel}>
        <h1 ref={heading} tabIndex={-1}>已完成 {questions.length} 道题</h1>
        <p>你可以返回检查答案，或直接查看本次测评结果。</p>
        <nav className={styles.actions} aria-label="完成选项">
          <button className={styles.secondary} onClick={() => setStep('questions')}>返回检查</button>
          <button className={styles.primary} onClick={() => setResult(scoreAssessment(answers))}>查看结果</button>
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
      <p className={styles.kicker}>{isScale ? '使用倾向' : '情境判断'} · 第 {index + 1} 题</p>
      <h1 id="question-heading" ref={heading} tabIndex={-1}>{question.title ?? ('stem' in question ? question.stem[0] : '')}</h1>
      <p>{isScale ? bank.scaleInstruction : bank.situationInstruction}</p>
      {!isScale && 'stem' in question && question.stem.map((paragraph) => <p className={styles.scenario} key={paragraph}>{paragraph.split('**').map((part, index) => index % 2 ? <strong key={index}>{part}</strong> : part)}</p>)}
      <fieldset className={styles.choices} aria-labelledby="question-heading" key={question.id}>
        <div className={isScale ? styles.scale : styles.options}>
          {isScale ? scale.map(({ label, value }) => (
            <label className={styles.scaleChoice} key={value} data-value={value}>
              <input type="radio" name={question.id} value={value} checked={answers[question.id] === value} onChange={() => select(value)} />
              <span className={styles.circle} aria-hidden="true" />
              <span>{label}</span>
            </label>
          )) : 'options' in question && question.options.map(({ key, text }, optionIndex) => (
            <label className={styles.option} key={key}>
              <input type="radio" name={question.id} value={key} checked={answers[question.id] === key} onChange={() => select(situationKeys[optionIndex])} />
              <span><strong>{key}.</strong> {text}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <nav className={styles.actions} aria-label="题目导航">
        {index === 0 ? <button className={styles.secondary} onClick={() => setStep('consent')}>测评说明</button> :
          <button className={styles.secondary} onClick={() => setIndex(index - 1)}>上一题</button>}
        <button className={styles.primary} disabled={!answered} onClick={next}>
          {index === questions.length - 1 ? '检查答卷' : '下一题'}
        </button>
      </nav>
    </main>
  );
}
