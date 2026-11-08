'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import bank from '../../data/questionnaire.json';
import type { Consent } from '../../server/collection';
import styles from '../site.module.css';

const scores = [5, 4, 3, 2, 1] as const;
const situationKeys = ['A', 'B', 'C', 'D'] as const;
type Answer = (typeof scores)[number] | (typeof situationKeys)[number];
const questions = bank.questions;
const scale = scores.map((value, index) => ({ label: bank.scale[index], value }));

export default function Assessment({ consentVersion, researchConsent }: { consentVersion?: string; researchConsent?: Consent }) {
  const saveLocally = Boolean(consentVersion && !researchConsent);
  const router = useRouter();
  const [consent, setConsent] = useState(false);
  const [step, setStep] = useState<'consent' | 'questions' | 'review'>('consent');
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Partial<Record<string, Answer>>>({});
  const heading = useRef<HTMLHeadingElement>(null);
  const submissionKey = useRef<string | null>(null);
  const inFlight = useRef(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState('');
  const question = questions[index];
  const isScale = question.kind === 'scale';
  const answered = Object.hasOwn(answers, question.id);
  const count = Object.keys(answers).length;

  useEffect(() => {
    window.scrollTo(0, 0);
    heading.current?.focus({ preventScroll: true });
  }, [step, index]);

  function select(value: Answer) {
    if (answers[question.id] !== value) submissionKey.current = null;
    setAnswers((current) => ({ ...current, [question.id]: value }));
  }

  async function submit() {
    if (inFlight.current || !consentVersion || !consent || !questions.every(({ id }) => Object.hasOwn(answers, id))) return;
    inFlight.current = true;
    setSaving(true);
    setSaveError('');
    try {
      submissionKey.current ??= crypto.randomUUID();
      const response = await fetch('/api/submissions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ submissionKey: submissionKey.current, answers, consent: { accepted: consent, version: consentVersion } }),
      });
      const payload = await response.json();
      if (!response.ok || payload.saved !== true) {
        setSaveError(typeof payload.error === 'string' ? payload.error : '答卷暂未确认保存，请重试。');
        return;
      }
      router.push('/assessment/result');
    } catch {
      setSaveError('答卷暂未确认保存。请保留当前页面并重试。');
    } finally {
      inFlight.current = false;
      setSaving(false);
    }
  }

  function next() {
    if (!answered) return;
    if (index < questions.length - 1) setIndex(index + 1);
    else if (questions.every(({ id }) => Object.hasOwn(answers, id))) setStep('review');
  }

  if (step === 'consent') {
    return (
      <main className={`${styles.panel} ${styles.consentPanel}`}>
        <p className={styles.kicker}>参与前请阅读</p>
        <h1 ref={heading} tabIndex={-1}>研究说明与知情同意</h1>
        <section className={styles.consentSection}>
          <h2>研究目的</h2>
          <p>{researchConsent?.purpose ?? '本研究面向在校大学生，旨在了解生成式 AI 使用倾向与情境判断表现，并检验问卷的测量质量。'}</p>
          <h2>作答与参与</h2>
          <p>{researchConsent?.eligibility ?? '正式施测计划收集 29 道题的答案，用于研究分析，原则上无需提供姓名、学号或手机号。参与自愿，作答期间可随时关闭页面退出。'}</p>
          <p>{bank.completionInstruction}</p>
          {researchConsent && <>
            <h2>数据用途与访问</h2><p>{researchConsent.dataUse}</p>
            <h2>保存期限</h2><p>{researchConsent.retention}</p>
            <h2>退出与撤回</h2><p>{researchConsent.withdrawal}</p>
            <h2>研究联系</h2><p>{researchConsent.contact}</p>
          </>}
        </section>
        {!researchConsent && <p className={styles.notice}>{saveLocally
          ? '本地数据库验证仅使用模拟答案。提交后会保存到本地数据库，并标记为测试数据。'
          : '当前是本地预览。答案只在本次页面中暂存，刷新或离开后清除。正式施测的研究联系信息和数据使用说明将在上线前确认。'}</p>}
        <label className={styles.consent}>
          <input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
          {researchConsent ? '我已阅读上述说明，并自愿参加本研究。' : '我已阅读上述说明，自愿开始试答。'}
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
        <h1 ref={heading} tabIndex={-1}>已完成 29 道题</h1>
        <p>{researchConsent ? '你可以返回检查答案，或提交本次答卷。' : saveLocally ? '你可以返回检查答案，或将模拟答卷保存到本地数据库。' : '你可以返回检查答案。本次试答仅保留在当前页面中。'}</p>
        {saveError && <p className={styles.notice} role="alert">{saveError}</p>}
        <nav className={styles.actions} aria-label="完成选项">
          <button className={styles.secondary} disabled={saving} onClick={() => setStep('questions')}>返回检查</button>
          {consentVersion
            ? <button className={styles.primary} disabled={saving} onClick={submit}>{saving ? '正在保存…' : researchConsent ? '提交答卷' : '提交模拟答卷'}</button>
            : <Link className={styles.primary} href="/">结束试答</Link>}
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
              <input type="radio" name={question.id} value={value} checked={answers[question.id] === value} onChange={() => select(value)} />
              <span className={styles.circle} aria-hidden="true" />
              <span>{label}</span>
            </label>
          )) : question.options.map(({ key, text }, optionIndex) => (
            <label className={styles.option} key={key}>
              <input type="radio" name={question.id} value={key} checked={answers[question.id] === key} onChange={() => select(situationKeys[optionIndex])} />
              <span><strong>{key}.</strong> {text}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <nav className={styles.actions} aria-label="题目导航">
        {index === 0 ? <button className={styles.secondary} onClick={() => setStep('consent')}>研究说明</button> :
          <button className={styles.secondary} onClick={() => setIndex(index - 1)}>上一题</button>}
        <button className={styles.primary} disabled={!answered} onClick={next}>
          {index === questions.length - 1 ? (researchConsent ? '检查答卷' : '查看试答状态') : '下一题'}
        </button>
      </nav>
    </main>
  );
}
