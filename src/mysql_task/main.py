import pymysql
from mysql_task.config import prompt_db_config
from mysql_task.db import check_connection
from mysql_task.service import (
    add_course,
    course_avg_grades,
    list_student_courses,
    query_students,
    update_student_name,
)


def init_db_session() -> bool:
    """启动时输入数据库账号密码并验证连通性"""
    force_prompt = False
    while True:
        try:
            prompt_db_config(force=force_prompt)
            check_connection()
            print("数据库连接成功！")
            return True
        except ValueError:
            print("端口号必须为整数，请重新输入。")
            force_prompt = True
        except pymysql.Error as e:
            print(f"数据库连接失败: {e}")
            retry = input("是否重新输入连接信息？(y/n，默认 y): ").strip().lower()
            if retry == "n":
                return False
            force_prompt = True
        except (KeyboardInterrupt, EOFError):
            print("\n已取消连接。")
            return False


def main() -> None:
    """

    :rtype: None
    """
    if not init_db_session():
        return

    menu = {
        "1": ("查询学生信息（支持多条件组合）", query_students),
        "2": ("查看每个学生选修的课程名集合", list_student_courses),
        "3": ("查看每门课程及选修学生的平均成绩", course_avg_grades),
        "4": ("查询并修改指定学生姓名", update_student_name),
        "5": ("添加新课程", add_course),
    }

    while True:
        print("\n========== 学生课程管理系统 ==========")
        for key, (label, _) in menu.items():
            print(f"{key}. {label}")
        print("0. 退出系统")
        print("======================================")

        try:
            choice = input("请选择功能编号 (0-5): ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n已退出系统。")
            break

        if choice == "0":
            print("已退出系统。")
            break

        action = menu.get(choice)
        if not action:
            print("无效选项，请输入 0 到 5 之间的数字。")
            continue

        try:
            action[1]()
        except pymysql.Error as e:
            print(f"数据库操作出错: {e}")


if __name__ == "__main__":
    main()