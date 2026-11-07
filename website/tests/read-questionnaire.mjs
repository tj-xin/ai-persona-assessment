import { readFileSync } from 'node:fs';

export function readQuestionnaire() {
  const directory = new URL('../../questionnaire/', import.meta.url);
  const file = new URL('大学生生成式AI使用倾向与情境判断能力测评问卷.md', directory);
  const source = readFileSync(file, 'utf8').replaceAll('\r\n', '\n');
  const [, scaleSection, situations] = source.split(/^## [二三四]、.*$/m);
  const scale = scaleSection.match(/^\*\*非常同意.+?\*\*$/m)[0].slice(2, -2).split('｜');
  const scaleInstruction = scaleSection.match(/^请根据.+$/m)[0];
  const situationInstruction = situations.match(/^请阅读.+$/m)[0].replaceAll('**', '');
  const questions = Array.from(scaleSection.matchAll(/^\*\*(Q\d{2})\.\*\* (.+)$/gm), ([, id, text]) => ({
    id, kind: 'scale', stem: [text], options: [],
  }));
  for (const block of situations.trim().split(/^### /m).slice(1)) {
    const [heading, ...paragraphs] = block.trim().split(/\n\n+/);
    const [id, title] = heading.split('：');
    const options = paragraphs.splice(-4).map((line) => {
      const [, key, text] = line.match(/^([A-D])\. (.+)$/);
      return { key, text };
    });
    questions.push({ id, kind: 'situation', title, stem: paragraphs, options });
  }
  const completionInstruction = scaleSection.match(/^正式完整答卷须完成全部29道题。.+$/m)[0];
  return { version: 'V1.2', completionInstruction, scale, scaleInstruction, situationInstruction, questions };
}
