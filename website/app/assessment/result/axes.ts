export const axisLabels = [
  { title: 'AI协作风格', left: '按需引导', right: '积极引导', color: '#83b8ff' },
  { title: '信息处理风格', left: '按需核验', right: '主动核验', color: '#b498ff' },
  { title: 'AI使用考量', left: '情境考量', right: '审慎考量', color: '#f6a3db' },
] as const;

export type Axis = (typeof axisLabels)[number] & { offset: number };

export function buildAxes(scores: readonly [number, number, number]): Axis[] {
  return axisLabels.map((axis, index) => ({
    ...axis,
    offset: (scores[index] - 3) / 2,
  }));
}
