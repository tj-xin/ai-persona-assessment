'use client';

import { useState } from 'react';
import type { Axis } from './axes';
import AxisList from './axis-list';
import styles from './result.module.css';

type Card = {
  name: string;
  code: string;
  subtitle: string;
  quote: string;
  accent: string;
  secondary: string;
  axes: Axis[];
  publicUrl?: string;
};

function drawCard(context: CanvasRenderingContext2D, card: Card) {
  const font = '"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", system-ui, sans-serif';
  const margin = 76;
  const width = 748;
  const background = context.createLinearGradient(0, 0, 900, 1120);
  background.addColorStop(0, '#261539');
  background.addColorStop(1, '#090515');
  context.fillStyle = background;
  context.fillRect(0, 0, 900, 1120);
  context.strokeStyle = card.secondary;
  context.lineWidth = 2;
  context.strokeRect(34, 34, 832, 1052);

  function line(value: string, y: number, size: number, color: string, weight = 500) {
    context.font = `${weight} ${size}px ${font}`;
    context.fillStyle = color;
    context.fillText(value, margin, y);
  }

  function paragraph(value: string, y: number, size: number, color: string) {
    context.font = `500 ${size}px ${font}`;
    let current = '';
    for (const character of value) {
      if (context.measureText(current + character).width > width && current) {
        line(current, y, size, color);
        y += size * 1.55;
        current = '';
      }
      current += character;
    }
    line(current, y, size, color);
  }

  line('AI Persona', 119, 30, '#f7efff', 700);
  const code = context.createLinearGradient(margin, 0, margin + 245, 0);
  code.addColorStop(0, card.accent);
  code.addColorStop(1, card.secondary);
  context.fillStyle = code;
  context.font = '750 94px system-ui, sans-serif';
  context.fillText(card.code, margin, 236);
  line(card.name, 328, 65, '#f7efff', 750);
  paragraph(card.subtitle, 397, 31, '#dfd1ee');

  card.axes.forEach(({ title, left, right, color, offset }, index) => {
    const y = 485 + index * 126;
    const center = margin + width / 2;
    const marker = center + offset * width / 2;
    line(title, y, 28, '#f7efff', 650);
    context.fillStyle = '#584568';
    context.fillRect(margin, y + 24, width, 4);
    context.fillStyle = color;
    context.fillRect(Math.min(center, marker), y + 23, Math.abs(center - marker), 6);
    context.fillRect(center - 1, y + 17, 2, 18);
    context.beginPath();
    context.arc(marker, y + 26, 6, 0, 2 * Math.PI);
    context.fill();
    line(left, y + 65, 23, '#dfd1ee');
    context.textAlign = 'right';
    context.fillText(right, margin + width, y + 65);
    context.textAlign = 'left';
  });
  paragraph(card.quote, 914, 31, '#f7efff');
  if (card.publicUrl) {
    context.font = `500 22px ${font}`;
    context.fillStyle = '#dfd1ee';
    context.fillText(card.publicUrl, margin, 1032, width);
  }
}

export default function ShareCard(card: Card) {
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);

  async function download() {
    setBusy(true);
    setStatus('');
    try {
      await document.fonts.ready;
      const canvas = document.createElement('canvas');
      canvas.width = 900;
      canvas.height = 1120;
      const context = canvas.getContext('2d');
      if (!context) throw new Error('Canvas unavailable');
      drawCard(context, card);
      const png = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/png'));
      if (!png) throw new Error('PNG unavailable');
      const url = URL.createObjectURL(png);
      const link = document.createElement('a');
      link.href = url;
      link.download = `AI-Persona-${card.code}.png`;
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 30000);
      setStatus('图片保存已开始');
    } catch {
      setStatus('图片保存失败，请重试');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={styles.share} aria-labelledby="share-heading">
      <div>
        <p className={styles.index}>分享你的结果</p>
        <h2 id="share-heading">分享卡片</h2>
        <p>保存图片，与朋友分享你的 AI 使用风格。</p>
        <button type="button" className={styles.download} disabled={busy} onClick={download}>
          {busy ? '正在生成…' : '保存图片'}
        </button>
        <p className={styles.shareStatus} role="status">{status}</p>
      </div>
      <figure className={styles.card}>
        <p className={styles.index}>AI Persona</p>
        <p className={styles.cardCode}>{card.code}</p>
        <figcaption>{card.name}</figcaption>
        <p>{card.subtitle}</p>
        <AxisList axes={card.axes} />
        <blockquote>{card.quote}</blockquote>
        {card.publicUrl && <small>{card.publicUrl}</small>}
      </figure>
    </section>
  );
}
