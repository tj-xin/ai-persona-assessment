import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import Link from 'next/link';
import './globals.css';

export const metadata: Metadata = {
  title: 'AI Persona · 生成式 AI 使用风格测评',
  description: '探索你的生成式 AI 使用风格与情境判断。',
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>
        <header>
          <Link href="/">AI <strong>Persona</strong></Link>
          {process.env.NODE_ENV === 'development' && <span>本地预览 · V1.2</span>}
        </header>
        {children}
      </body>
    </html>
  );
}
