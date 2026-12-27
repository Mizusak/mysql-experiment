"""一键直连真实本地 MySQL 运行学生课程管理系统全部 5 个功能，并生成高清终端风格 PNG 截图。

特点：
1. 复用本项目真实代码 (config.py / db.py / service.py)，密码仅在本地终端交互输入，不写入任何文件。
2. 所有修改类操作（功能4 修改姓名、功能5 添加新课程）在截图完成后自动还原/清理，不污染数据库。
3. 使用 Consolas + 微软雅黑 按终端网格（ASCII 1格、中文 2格、Tab 8格对齐）渲染高清 PNG。
4. 截图输出到项目根目录下的 screenshots/ 文件夹。

运行方式（使用 uv 虚拟环境，且不污染 pyproject.toml / uv.lock）：
    uv run --with pillow python scripts/capture_screenshots.py
"""

from __future__ import annotations

import builtins
import io
import sys
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pymysql
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
OUT_DIR = ROOT_DIR / "screenshots"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mysql_task import config, db, service  # noqa: E402

# ---------------------------------------------------------------------------
# 终端配色（纯白背景 + 纯黑前景）
# ---------------------------------------------------------------------------
BG_COLOR = (255, 255, 255)
TITLEBAR_BG = (242, 242, 242)
BORDER_COLOR = (190, 190, 190)
TITLE_TEXT_COLOR = (0, 0, 0)
TEXT_COLOR = (0, 0, 0)
DIM_COLOR = (0, 0, 0)
INPUT_COLOR = (0, 0, 0)
CMD_COLOR = (0, 0, 0)
PROMPT_PREFIX_COLOR = (0, 0, 0)
SUCCESS_COLOR = (0, 0, 0)

MENU_LINES = [
    "",
    "========== 学生课程管理系统 ==========",
    "1. 查询学生信息（支持多条件组合）",
    "2. 查看每个学生选修的课程名集合",
    "3. 查看每门课程及选修学生的平均成绩",
    "4. 查询并修改指定学生姓名",
    "5. 添加新课程",
    "0. 退出系统",
    "======================================",
]

FONT_DIR = Path(r"C:\Windows\Fonts")
SCALE = 2  # 2x 超采样，清晰锐利
FONT_SIZE = 16 * SCALE
LINE_HEIGHT = 26 * SCALE
PAD_X = 24 * SCALE
PAD_Y = 18 * SCALE
TITLEBAR_H = 38 * SCALE
TAB_STOP = 8


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for name in candidates:
        path = FONT_DIR / name
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


ASCII_FONT = _load_font(["consola.ttf", "cour.ttf", "arial.ttf"], FONT_SIZE)
CJK_FONT = _load_font(["msyh.ttc", "Deng.ttf", "simhei.ttf", "simsun.ttc"], FONT_SIZE)
UI_FONT = _load_font(["msyh.ttc", "segoeui.ttf", "arial.ttf"], 13 * SCALE)

# 按 'M' 的宽度作为等宽 1 格宽度，确保 ASCII / CJK 混合表格严格对齐
_DUMMY_DRAW = ImageDraw.Draw(Image.new("RGB", (10, 10)))
CELL_W = max(1, round(_DUMMY_DRAW.textlength("M", font=ASCII_FONT)))


def char_cells(ch: str) -> int:
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 2
    return 1


def is_cjk(ch: str) -> bool:
    return ord(ch) > 127


def layout_line_segments(segments: list[tuple[str, tuple[int, int, int]]]) -> list[tuple[str, tuple[int, int, int], int]]:
    """展开 Tab 并计算每个字符在终端网格上的起始列。"""
    placed: list[tuple[str, tuple[int, int, int], int]] = []
    col = 0
    for text, color in segments:
        for ch in text:
            if ch == "\t":
                next_stop = ((col // TAB_STOP) + 1) * TAB_STOP
                col = next_stop
                continue
            w = char_cells(ch)
            placed.append((ch, color, col))
            col += w
    return placed


def measure_cols(placed: list[tuple[str, tuple[int, int, int], int]]) -> int:
    if not placed:
        return 0
    last_ch, _, last_col = placed[-1]
    return last_col + char_cells(last_ch)


def render_terminal_png(
    title: str,
    lines: list[list[tuple[str, tuple[int, int, int]]]],
    out_path: Path,
    subtitle: str = "学生课程管理系统 — MySQL 实跑输出",
) -> None:
    """将带颜色分段的终端输出渲染为高清 PNG。"""
    laid_out = [layout_line_segments(seg_list) for seg_list in lines]
    max_cols = max((measure_cols(l) for l in laid_out), default=60)
    min_cols = 76
    content_cols = max(max_cols, min_cols) + 2

    img_w = content_cols * CELL_W + PAD_X * 2
    img_h = TITLEBAR_H + PAD_Y * 2 + max(len(laid_out), 4) * LINE_HEIGHT

    img = Image.new("RGB", (img_w, img_h), BG_COLOR)
    draw = ImageDraw.Draw(img)

    # 标题栏
    draw.rectangle([0, 0, img_w, TITLEBAR_H], fill=TITLEBAR_BG)
    draw.line([0, TITLEBAR_H, img_w, TITLEBAR_H], fill=BORDER_COLOR, width=SCALE)

    # 左侧三个简洁圆点（浅灰风格，保持整体白底黑字协调）
    dot_y = TITLEBAR_H // 2
    dot_r = 5 * SCALE
    for i in range(3):
        cx = 18 * SCALE + i * 18 * SCALE
        draw.ellipse([cx - dot_r, dot_y - dot_r, cx + dot_r, dot_y + dot_r], fill=(195, 195, 195))

    # 标题文字
    title_text = f"{title}   |   {subtitle}"
    title_bbox = draw.textbbox((0, 0), title_text, font=UI_FONT)
    title_w = title_bbox[2] - title_bbox[0]
    title_h = title_bbox[3] - title_bbox[1]
    title_x = max(84 * SCALE, (img_w - title_w) // 2)
    draw.text((title_x, (TITLEBAR_H - title_h) // 2 - SCALE), title_text, font=UI_FONT, fill=TITLE_TEXT_COLOR)

    # 绘制文本行
    for row_idx, placed in enumerate(laid_out):
        y = TITLEBAR_H + PAD_Y + row_idx * LINE_HEIGHT
        for ch, color, col in placed:
            x = PAD_X + col * CELL_W
            if is_cjk(ch):
                font = CJK_FONT
                target_w = CELL_W * 2
                ch_w = draw.textlength(ch, font=font)
                ox = x + max(0, (target_w - ch_w) / 2)
                # 微软雅黑和 Consolas 基线微调
                draw.text((ox, y - SCALE), ch, font=font, fill=color)
            else:
                font = ASCII_FONT
                draw.text((x, y + 2 * SCALE), ch, font=font, fill=color)

    # 外边框
    draw.rectangle([0, 0, img_w - 1, img_h - 1], outline=BORDER_COLOR, width=SCALE)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


class TerminalRecorder:
    """捕获真实 stdout 与预设 input 交互，保留颜色语义。"""

    def __init__(self) -> None:
        self.lines: list[list[tuple[str, tuple[int, int, int]]]] = [[]]

    def _append(self, text: str, color: tuple[int, int, int]) -> None:
        parts = text.split("\n")
        for i, part in enumerate(parts):
            if part:
                self.lines[-1].append((part, color))
            if i < len(parts) - 1:
                self.lines.append([])

    def add_line(self, text: str, color: tuple[int, int, int] = TEXT_COLOR) -> None:
        self._append(text + "\n", color)

    def add_cmd(self, cmd: str) -> None:
        self._append(f"PS {ROOT_DIR}> ", PROMPT_PREFIX_COLOR)
        self._append(cmd + "\n", CMD_COLOR)

    def add_menu_choice(self, choice: str) -> None:
        for line in MENU_LINES:
            self.add_line(line, TEXT_COLOR)
        self._append("请选择功能编号 (0-5): ", TEXT_COLOR)
        self._append(choice + "\n", INPUT_COLOR)

    def finish_lines(self) -> list[list[tuple[str, tuple[int, int, int]]]]:
        lines = list(self.lines)
        while lines and not lines[-1]:
            lines.pop()
        return lines

    @contextmanager
    def capture(self, inputs: list[str] | None = None) -> Iterator[None]:
        queue = iter(inputs or [])
        orig_stdout = sys.stdout
        orig_input = builtins.input
        recorder = self

        class _Writer(io.TextIOBase):
            def write(self, s: str) -> int:
                color = SUCCESS_COLOR if ("成功" in s and "失败" not in s) else TEXT_COLOR
                recorder._append(s, color)
                return len(s)

            def flush(self) -> None:
                pass

        def _fake_input(prompt: str = "") -> str:
            if prompt:
                recorder._append(prompt, TEXT_COLOR)
            try:
                val = next(queue)
            except StopIteration as exc:
                raise EOFError("预设输入已耗尽") from exc
            recorder._append(val + "\n", INPUT_COLOR)
            return val

        sys.stdout = _Writer()
        builtins.input = _fake_input
        try:
            yield
        finally:
            sys.stdout = orig_stdout
            builtins.input = orig_input


def init_connection_interactively() -> dict[str, object]:
    """直接在用户真实终端中交互输入 MySQL 连接信息并校验连通性。"""
    force = False
    while True:
        try:
            cfg = config.prompt_db_config(force=force)
            db.check_connection()
            print("数据库连接成功！")
            return cfg
        except ValueError:
            print("端口号必须为整数，请重新输入。")
            force = True
        except pymysql.Error as e:
            print(f"数据库连接失败: {e}")
            retry = input("是否重新输入连接信息？(y/n，默认 y): ").strip().lower()
            if retry == "n":
                raise SystemExit(1)
            force = True


def capture_all() -> None:
    cfg = init_connection_interactively()
    saved: list[Path] = []

    # 0. 连接成功与主菜单
    rec = TerminalRecorder()
    rec.add_cmd("uv run mysql-task")
    rec.add_line("")
    rec.add_line("--- 连接本地 MySQL 数据库 ---")
    for label, key in [("主机", "host"), ("端口", "port"), ("数据库名", "database"), ("用户名", "user")]:
        rec._append(f"{label} [{cfg[key]}]: ", TEXT_COLOR)
        rec._append("\n", INPUT_COLOR)
    pwd_hint = "（已隐藏输入）" if cfg.get("password") else ""
    rec._append("密码（输入时不显示，直接回车为空密码）: ", TEXT_COLOR)
    rec.add_line(pwd_hint, DIM_COLOR)
    rec.add_line("数据库连接成功！", SUCCESS_COLOR)
    for line in MENU_LINES:
        rec.add_line(line, TEXT_COLOR)
    p = OUT_DIR / "00_connect_and_menu.png"
    render_terminal_png("00 连接与主菜单", rec.finish_lines(), p)
    saved.append(p)

    # 1. 功能1：查询全体学生
    rec = TerminalRecorder()
    rec.add_menu_choice("1")
    with rec.capture(["", "", "", ""]):
        service.query_students()
    p = OUT_DIR / "01_query_all_students.png"
    render_terminal_png("01 功能一：查询全体学生", rec.finish_lines(), p)
    saved.append(p)

    # 2. 功能1：多条件组合查询（至少针对两个字段）
    rec = TerminalRecorder()
    rec.add_menu_choice("1")
    with rec.capture(["刘", "女", "", ""]):
        service.query_students()
    rec.add_line("")
    rec.add_line("# 再演示另一组多字段组合条件：所在系 = CS 且 年龄 >= 20", DIM_COLOR)
    rec.add_menu_choice("1")
    with rec.capture(["", "", "CS", "20"]):
        service.query_students()
    p = OUT_DIR / "02_query_students_filtered.png"
    render_terminal_png("02 功能一：多条件组合查询学生", rec.finish_lines(), p)
    saved.append(p)

    # 3. 功能2：每个学生选修的课程名集合
    rec = TerminalRecorder()
    rec.add_menu_choice("2")
    with rec.capture():
        service.list_student_courses()
    p = OUT_DIR / "03_student_courses.png"
    render_terminal_png("03 功能二：学生选修课程名集合", rec.finish_lines(), p)
    saved.append(p)

    # 4. 功能3：每门课程及选修学生的平均成绩
    rec = TerminalRecorder()
    rec.add_menu_choice("3")
    with rec.capture():
        service.course_avg_grades()
    p = OUT_DIR / "04_course_avg_grades.png"
    render_terminal_png("04 功能三：每门课程及平均成绩", rec.finish_lines(), p)
    saved.append(p)

    # 5. 功能4：查询并修改指定学生姓名（结束后自动还原）
    student = db.fetch_one("SELECT Sno, Sname FROM Student ORDER BY Sno LIMIT 1")
    restored_notes: list[str] = []
    if student:
        target_sno, orig_name = student
        temp_name = "李明" if orig_name != "李明" else "王小明"
        rec = TerminalRecorder()
        rec.add_menu_choice("4")
        try:
            with rec.capture([str(target_sno), temp_name]):
                service.update_student_name()
        finally:
            db.execute_write("UPDATE Student SET Sname = %s WHERE Sno = %s", (orig_name, target_sno))
        restored_notes.append(f"已将学生 {target_sno} 的姓名还原为「{orig_name}」")
        p = OUT_DIR / "05_update_student_name.png"
        render_terminal_png("05 功能四：查询并修改学生姓名", rec.finish_lines(), p)
        saved.append(p)
    else:
        print("提示：Student 表为空，跳过功能4截图。")

    # 6. 功能5：添加新课程（结束后自动删除临时新增课程）
    max_row = db.fetch_one("SELECT MAX(Cno) FROM Course")
    new_cno = int(max_row[0] or 0) + 1 if max_row else 1
    first_course = db.fetch_one("SELECT Cno FROM Course ORDER BY Cno LIMIT 1")
    cpno_str = str(first_course[0]) if first_course else ""
    new_cname = "计算机网络"
    new_credit = "3"

    rec = TerminalRecorder()
    rec.add_menu_choice("5")
    inserted = False
    try:
        with rec.capture([str(new_cno), new_cname, cpno_str, new_credit]):
            service.add_course()
        check = db.fetch_one("SELECT Cno, Cname, Cpno, Ccredit FROM Course WHERE Cno = %s", (new_cno,))
        if check:
            inserted = True
            rec.add_line("")
            rec.add_line("--- 验证查询：新增后的课程列表 ---", DIM_COLOR)
            with rec.capture():
                service.course_avg_grades()
    finally:
        if inserted:
            db.execute_write("DELETE FROM Course WHERE Cno = %s", (new_cno,))
            restored_notes.append(f"已删除测试新增课程 {new_cno}《{new_cname}》")

    p = OUT_DIR / "06_add_course.png"
    render_terminal_png("06 功能五：添加新课程", rec.finish_lines(), p)
    saved.append(p)

    print(f"\n已成功生成 {len(saved)} 张实跑截图，保存位置：{OUT_DIR}")
    for item in saved:
        print(f"  - {item.name}")
    for note in restored_notes:
        print(f"  [自动还原] {note}")
    print("所有临时测试修改均已自动还原，数据库保持原状。")


def run_self_test(out_dir: Path) -> None:
    """仅用于检查字体、对齐和配色渲染效果（不连接数据库）。"""
    rec = TerminalRecorder()
    rec.add_cmd("python scripts/capture_screenshots.py")
    rec.add_menu_choice("1")
    rec.add_line("--- 查询学生信息（示例排版测试）---")
    rec.add_line("共查到 2 条记录：")
    rec.add_line("学号\t姓名\t性别\t年龄\t所在系")
    rec.add_line("-" * 40)
    rec.add_line("95001\t李勇\t男\t20\tCS")
    rec.add_line("95002\t刘晨\t女\t19\tIS")
    p = out_dir / "self_test_render.png"
    render_terminal_png("渲染自检", rec.finish_lines(), p, subtitle="排版与字体自检（非数据库结果）")
    print(f"self-test saved: {p}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        run_self_test(Path(sys.argv[2]))
    else:
        capture_all()
