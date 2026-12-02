"""Workbook publication after readback from the candidate export."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from decision_v3 import actual_fields
from execution_contract import digest, read
from production_v3 import write_cards

CARD_SHEET = "十字段口播"
CARD_COLUMNS = ("稿件ID", "平台", "目标受众", "选题", "内容切入点", "封面主标题", "封面副标题",
                "黄金开场0–3秒", "3–8秒营销", "正文", "Calling", "评论")


def card_rows(batch, topics):
    rows = [CARD_COLUMNS]
    for script in batch["scripts"]:
        topic = topics[script["plan_id"]]
        fields = actual_fields(script, topic)
        rows.append((script["id"], script["platform"], fields["audience"],
                     topic["decision_v3"]["expression_calibration"]["topic"], fields["content_entry"],
                     fields["cover_main"], fields["cover_sub"], fields["hook_0_3"],
                     fields["bridge_3_8"], fields["body"], fields["calling"], fields["comment"]))
    return rows


def export_with_readback(run_export, argv, output, run, batch, production=None, mode="none",
                        topics=None):
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    if output is None or output.suffix.lower() != ".xlsx":
        raise ValueError("M11 requires a workbook output path ending in .xlsx")
    manifest = output.with_suffix(".delivery.json")
    if output.exists() or manifest.exists():
        raise ValueError("M11 output already exists; use a new versioned filename")
    args = [part for part in argv]
    flag_index = next((i for i, arg in enumerate(args) if arg == "--output" or arg.startswith("--output=")), None)
    if flag_index is None:
        raise ValueError("M11 requires --output")
    with TemporaryDirectory(dir=output.parent) as scratch:
        workbook = Path(scratch) / output.name
        if args[flag_index] == "--output":
            args[flag_index + 1] = str(workbook)
        else:
            args[flag_index] = f"--output={workbook}"
        run_export(args)
        card = card_rows(batch, topics) if topics else None
        if mode != "none" or card:
            production_book = load_workbook(workbook)
            try:
                if mode != "none":
                    write_cards(production_book, production, mode)
                if card:
                    if CARD_SHEET in production_book:
                        raise ValueError("M11 ten-field sheet already exists")
                    sheet = production_book.create_sheet(CARD_SHEET)
                    for number, values in enumerate(card, 1):
                        sheet.append(values)
                        for cell in sheet[number]:
                            cell.data_type = "s"
                            cell.alignment = Alignment(wrap_text=True, vertical="top")
                            if number == 1:
                                cell.fill = PatternFill(patternType="solid", fgColor="284C60")
                                cell.font = Font(bold=True, color="FFFFFF")
                    for number, width in enumerate((15, 15, 29, 34, 32, 29, 29, 26, 32, 75, 36, 36), 1):
                        sheet.column_dimensions[get_column_letter(number)].width = width
                    sheet.freeze_panes = "C2"
                    sheet.auto_filter.ref = sheet.dimensions
                production_book.save(workbook)
            finally:
                production_book.close()
        loaded = load_workbook(workbook)
        try:
            sheet_names = loaded.sheetnames
            if card and list(loaded[CARD_SHEET].values) != card:
                raise ValueError("M11 ten-field card readback failed")
            script_ids = {s["id"] for s in batch["scripts"]}
            hits = {s: [] for s in script_ids}
            for sheet in loaded:
                for row in sheet.iter_rows(values_only=True):
                    if len(row) == 17 and row[0] in script_ids:
                        hits[row[0]].append((sheet.title, row))
            field_map = {}
            for kind, name in (("04", "04真人分段指令"), ("05", "05 H3逐镜指令")):
                if kind in mode:
                    actual = [row[:4] for row in loaded[name].iter_rows(min_row=2, values_only=True)]
                    expected = [(card["script_id"], shot["id"], shot["segment_id"], shot["text"])
                                for card in production["cards"] for shot in card[kind]]
                    if actual != expected:
                        raise ValueError(f"M11 {kind} card transcript readback failed")
            for script in batch["scripts"]:
                script_id = script["id"]
                if len(hits[script_id]) != 1:
                    raise ValueError(f"M11 readback could not resolve one script row: {script_id}")
                sheet_name, row = hits[script_id][0]
                speech = "\n".join(seg["text"] for seg in script["segments"])
                comment = script["comment_hook"]["line"]
                if (row[2], row[3], row[4], row[16]) != (
                        script["audience"], script["cover_main"], script["cover_sub"], speech
                ) or row[9] not in {comment, "不并行启用：" + comment}:
                    raise ValueError(f"M11 readback of lock, speech or comments failed: {script_id}")
                field_map[script_id] = sheet_name
        finally:
            loaded.close()
        status = read(run / "v3.6.1-validation-status.json")["status"]
        record = {"version": "3.8.1" if card else "3.8.0", "file_name": output.name,
                  "sha256": digest(workbook),
                  "sheet_names": sheet_names, "script_to_sheet": field_map, "lock_check": "PASS",
                  "readback_status": "PASS", "acceptance_status": status}
        if card:
            record["ten_field_readback_sheet"] = CARD_SHEET
        candidate = Path(scratch) / manifest.name
        candidate.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.link(workbook, output)
        try:
            os.link(candidate, manifest)
        except OSError:
            output.unlink()
            raise
