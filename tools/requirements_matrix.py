"""Enumerate specification clauses with evidence status at the current milestone."""
import csv
import re
from pathlib import Path

source = Path("docs/MASTER_REQUIREMENTS.txt").read_text(encoding="utf-8-sig")
rows = []
chapter = 0
section = ""
sequence = 0

def evaluate(ch, clause):
    if ch == 1 and ("建立 AGENTS.md" in clause or "逐条编号" in clause):
        return "PASS", "AGENTS.md; docs/requirements_matrix.csv"
    if ch == 3 and "输出 docs/skills.lock.json" in clause:
        return "PASS", "docs/skills.lock.json; docs/evidence/ui-pro-max.txt"
    if ch == 4 and "验证：" in clause:
        return "PASS", "docs/evidence/mcp_results.json; docs/evidence/viewport.png"
    if ch == 23 and clause.strip() == "adb install -r KL.apk":
        return "PASS", "docs/evidence/stage2/android/validation.txt; Android 16 emulated ARM64 baseline"
    if ch == 23 and clause.strip().startswith("adb shell am start -W"):
        return "PASS", "docs/evidence/stage2/android/start.txt; Android 16 emulated ARM64 baseline"
    if ch == 24 and "自动化需实际运行，失败时读取真实日志，修复重跑" in clause:
        return "PASS", "GitHub Actions 46213601418/46213749776/46216028937; docs/stage2.md"
    if ch == 23 and clause.strip() in ("unzip -t KL.apk","apksigner verify --verbose --print-certs KL.apk",
                                      "aapt2 dump badging KL.apk","apkanalyzer manifest print KL.apk",
                                      "zipalign -c -P 16 -v 4 KL.apk"):
        return "PASS", "docs/evidence Android static validation logs"
    if ch in {11,12,15,16,19,21,22} and not re.search("摄影|步行|视觉|离线|资源|主菜单|地图|暂停|运行",clause):
        return "NOT_STARTED",""
    if re.search("GitHub Actions.*实际运行|完整跨区|正式标签|最终公开下载|真机|所有场景照片级",clause):
        return "BLOCKED", "docs/gates.md; docs/evidence/android-smoke.txt"
    if ch in {2,3,4,5,6,7,8,9,10,13,14,17,18,20,22,23,24,25,26,27,28} or re.search("步行|地图|暂停|主菜单",clause) and ch in {16,19}:
        return "IN_PROGRESS", "docs/gates.md"
    return "NOT_STARTED",""

for line_no, line in enumerate(source.splitlines(), 1):
    header = re.match(r"^(\d\d)｜(.*)$", line)
    if header:
        chapter,section,sequence = int(header[1]),header[2],0
        continue
    if line.startswith("附："):
        break
    if not chapter or not line.strip() or line.startswith("参考：") or line.startswith("https://"):
        continue
    for text in re.split(r"。(?=\S)",line.strip()):
        if len(text.strip()) < 5:
            continue
        sequence += 1
        status,evidence = evaluate(chapter,text)
        rows.append((f"{chapter:02}.{sequence:03}",section,line_no,status,evidence,text))

with Path("docs/requirements_matrix.csv").open("w",newline="",encoding="utf-8-sig") as out:
    writer = csv.writer(out)
    writer.writerow(["id","chapter","source_line","status","evidence","requirement"])
    writer.writerows(rows)
print("requirements:",len(rows),"chapters:",len({r[0][:2] for r in rows}))
