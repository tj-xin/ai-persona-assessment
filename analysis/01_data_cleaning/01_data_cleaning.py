"""AI Persona 数据清洗与计分复核（仅使用 Python 标准库）。"""
import argparse
import csv
from collections import Counter
from fractions import Fraction
from pathlib import Path

QUESTIONS = [f"Q{i:02d}" for i in range(1, 30)]
LIKERT = QUESTIONS[:24]
SJT = QUESTIONS[24:]
SJT_KEY = dict(zip(SJT, "BABDD"))
PERSONA_NAMES = {
    "HHH": "理性掌舵者", "HHL": "深度探索者",
    "HLH": "稳健创造者", "HLL": "灵感驱动者",
    "LHH": "审慎观察者", "LHL": "独立思考者",
    "LLH": "边界守护者", "LLL": "随性体验者",
}
REQUIRED = [
    "id", *QUESTIONS, "AC01", "attention_check_passed",
    "D1", "D2", "D3", *(f"{q}_score" for q in SJT),
    "sjt_total", "persona_code", "persona_name",
]


def require(condition, message):
    """显式检查，不通过则停止，避免自动修改原始数据。"""
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames
        require(fields is not None, "CSV 缺少表头。")
        require(len(fields) == len(set(fields)), "存在重复字段名。")
        require(set(REQUIRED).issubset(fields), "CSV 缺少必要字段。")
        rows = list(reader)
    require(bool(rows), "CSV 不包含答卷。")
    for line, row in enumerate(rows, 2):
        require(None not in row and all(
            value is not None and value.strip() for value in row.values()
        ), f"第 {line} 行存在缺失值、字段数量异常或空值，请人工核查。")
    return fields, rows


def verify_scores(row, line):
    """根据 V1.2 问卷及 V1.3 分数报告独立复核所有计分字段。"""
    prefix = f"第 {line} 行："
    require(all(row[q] in "12345" and len(row[q]) == 1 for q in [*LIKERT, "AC01"]),
            prefix + "量表题或注意力题编码非法。")
    require(all(row[q] in {"A", "B", "C", "D"} for q in SJT),
            prefix + "情境判断题编码非法。")

    # 维度均分：每个维度8道正向计分题。
    dimensions = [
        Fraction(sum(int(row[q]) for q in LIKERT[i:i+8]), 8)
        for i in range(0, 24, 8)
    ]
    for i, value in enumerate(dimensions, 1):
        require(Fraction(row[f"D{i}"]) == value, prefix + f"D{i}计分不一致。")

    # SJT：逐题二分计分，独立报告总分。
    correct = {q: int(row[q] == SJT_KEY[q]) for q in SJT}
    for q, score in correct.items():
        require(int(row[f"{q}_score"]) == score, prefix + f"{q}计分不一致。")
    require(int(row["sjt_total"]) == sum(correct.values()), prefix + "SJT总分不一致。")

    # 以理论中点3分类，严格大于3为H。
    code = "".join("H" if score > 3 else "L" for score in dimensions)
    require(row["persona_code"] == code, prefix + "Persona代码不一致。")
    require(row["persona_name"] == PERSONA_NAMES[code], prefix + "Persona名称不一致。")

    # 注意力检测仅用作质量标记。
    passed = row["AC01"] == "3"
    require(row["attention_check_passed"].upper() in {"TRUE", "FALSE"},
            prefix + "注意力检测标记非法。")
    require((row["attention_check_passed"].upper() == "TRUE") == passed,
            prefix + "注意力检测标记与AC01不一致。")
    return passed


def clean(raw_path, out_path):
    require(raw_path.resolve() != out_path.resolve(), "禁止覆盖原始数据。")
    fields, rows = read_csv(raw_path)
    require(len({row["id"] for row in rows}) == len(rows), "存在重复ID，请人工核查。")

    full_counts = Counter(tuple(row[k] for k in fields) for row in rows)
    require(max(full_counts.values()) == 1, "存在完全重复的记录，请人工核查。")
    pattern_counts = Counter(tuple(row[q] for q in QUESTIONS) for row in rows)
    repeated_patterns = sum(n - 1 for n in pattern_counts.values())
    straightline = sum(len({row[q] for q in LIKERT}) == 1 for row in rows)

    cleaned = []
    for line, row in enumerate(rows, 2):
        if verify_scores(row, line):
            cleaned.append(row)
    require(bool(cleaned), "没有通过注意力检测的记录，停止导出。")

    # 不改变字段、不重算覆盖原值，仅按AC01筛选；保留原始记录顺序。
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(cleaned)

    # 重新读取实际导出文件，逐字段核对原始通过记录。
    output_fields, output_rows = read_csv(out_path)
    require(output_fields == fields and output_rows == cleaned,
            "导出后的CSV与原始通过记录不一致。")
    print(f"原始答卷：{len(rows)}")
    print(f"字段数：{len(fields)}")
    print(f"注意力检测通过：{len(cleaned)}")
    print(f"注意力检测未通过：{len(rows) - len(cleaned)}")
    print(f"检测通过率：{len(cleaned)/len(rows):.2%}")
    print(f"完整答题模式重复的后续记录（仅标记）：{repeated_patterns}")
    print(f"24道量表题全部同选项（仅标记）：{straightline}")
    print("缺失值、非法编码、重复ID及所有计分字段检查通过。")
    print(f"已验证导出数据：{out_path}")


def main():
    # 默认可由项目根目录或 analysis/ 目录直接执行。
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=root / "data/raw/raw_responses.csv")
    parser.add_argument("--output", type=Path, default=root / "data/processed/cleaned_responses.csv")
    args = parser.parse_args()
    clean(args.input, args.output)


if __name__ == "__main__":
    main()
