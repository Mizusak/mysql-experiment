import pymysql
from mysql_task.db import execute_write, fetch_all, fetch_one

def query_students() -> None:
    """功能1：查询全体学生信息，或按多个字段组合条件筛选"""
    print("\n--- 查询学生信息（直接回车可查询全体学生，也可组合条件筛选）---")
    surname = input("姓氏前缀（如 刘，留空跳过）: ").strip()
    sex = input("性别（男/女，留空跳过）: ").strip()
    dept = input("所在系（如 CS/IS/MA，留空跳过）: ").strip()
    min_age_raw = input("最小年龄（整数，留空跳过）: ").strip()

    sql = "SELECT Sno, Sname, Ssex, Sage, Sdept FROM Student WHERE 1=1"
    params: list[object] = []

    if surname:
        sql += " AND Sname LIKE %s"
        params.append(f"{surname}%")

    if sex:
        sql += " AND Ssex = %s"
        params.append(sex)

    if dept:
        sql += " AND Sdept = %s"
        params.append(dept)

    if min_age_raw:
        try:
            min_age = int(min_age_raw)
        except ValueError:
            print("最小年龄输入无效，请输入整数。")
            return
        sql += " AND Sage >= %s"
        params.append(min_age)

    sql += " ORDER BY Sno"
    rows = fetch_all(sql, params)

    if not rows:
        print("未查询到符合条件的学生记录。")
        return

    print(f"\n共查到 {len(rows)} 条记录：")
    print("学号\t姓名\t性别\t年龄\t所在系")
    print("-" * 40)
    for sno, sname, ssex, sage, sdept in rows:
        age_str = str(sage) if sage is not None else "NULL"
        dept_str = sdept if sdept is not None else "NULL"
        print(f"{sno}\t{sname}\t{ssex}\t{age_str}\t{dept_str}")


def list_student_courses() -> None:
    """功能2：输出每个学生及其选修的课程名集合"""
    sql = """
    SELECT
        s.Sno,
        s.Sname,
        GROUP_CONCAT(c.Cname ORDER BY c.Cno SEPARATOR '、') AS courses
    FROM Student s
    LEFT JOIN SC sc ON s.Sno = sc.Sno
    LEFT JOIN Course c ON sc.Cno = c.Cno
    GROUP BY s.Sno, s.Sname
    ORDER BY s.Sno
    """
    rows = fetch_all(sql)

    if not rows:
        print("学生表中暂无数据。")
        return

    print("\n--- 学生选修课程名集合 ---")
    for sno, sname, courses in rows:
        course_set = f"{{{courses}}}" if courses else "{无}"
        print(f"{sno}\t{sname}\t-> {course_set}")


def course_avg_grades() -> None:
    """功能3：输出每门课程及其选修学生的平均成绩"""
    sql = """
    SELECT
        c.Cno,
        c.Cname,
        COUNT(sc.Sno) AS student_count,
        ROUND(AVG(sc.Grade), 2) AS avg_grade
    FROM Course c
    LEFT JOIN SC sc ON c.Cno = sc.Cno
    GROUP BY c.Cno, c.Cname
    ORDER BY c.Cno
    """
    rows = fetch_all(sql)

    if not rows:
        print("课程表中暂无数据。")
        return

    print("\n--- 每门课程及平均成绩 ---")
    print("课程号\t课程名\t\t选修人数\t平均成绩")
    print("-" * 44)
    for cno, cname, count, avg_grade in rows:
        avg_str = f"{avg_grade}" if avg_grade is not None else "暂无成绩"
        print(f"{cno}\t{cname}\t\t{count}\t\t{avg_str}")


def update_student_name() -> None:
    """功能4：查询指定学生后，修改其姓名，然后再显示"""
    sno = input("\n请输入要查询的学生学号: ").strip()
    if not sno:
        print("学号不能为空。")
        return

    select_sql = "SELECT Sno, Sname, Ssex, Sage, Sdept FROM Student WHERE Sno = %s"
    student = fetch_one(select_sql, (sno,))
    if not student:
        print(f"未找到学号为 {sno} 的学生。")
        return

    print(
        f"当前信息 -> 学号:{student[0]} | 姓名:{student[1]} | "
        f"性别:{student[2]} | 年龄:{student[3]} | 所在系:{student[4]}"
    )

    new_name = input("请输入新姓名: ").strip()
    if not new_name:
        print("新姓名不能为空，已取消修改。")
        return

    execute_write("UPDATE Student SET Sname = %s WHERE Sno = %s", (new_name, sno))

    updated = fetch_one(select_sql, (sno,))
    if updated:
        print(
            f"修改成功 -> 学号:{updated[0]} | 姓名:{updated[1]} | "
            f"性别:{updated[2]} | 年龄:{updated[3]} | 所在系:{updated[4]}"
        )


def add_course() -> None:
    """功能5：添加新课程"""
    print("\n--- 添加新课程 ---")
    try:
        cno = int(input("课程号（整数）: ").strip())
        cname = input("课程名: ").strip()
        if not cname:
            print("课程名不能为空。")
            return
        cpno_raw = input("先修课号（整数，无则直接回车）: ").strip()
        cpno = int(cpno_raw) if cpno_raw else None
        ccredit = int(input("学分（整数）: ").strip())
    except ValueError:
        print("输入格式有误，课程号、先修课号和学分必须为整数。")
        return

    sql = "INSERT INTO Course (Cno, Cname, Cpno, Ccredit) VALUES (%s, %s, %s, %s)"
    try:
        execute_write(sql, (cno, cname, cpno, ccredit))
        print(f"课程《{cname}》（课程号：{cno}）添加成功。")
    except pymysql.IntegrityError as e:
        print(f"添加失败（可能是课程号重复，或先修课号不存在）：{e}")

