from mysql_task.db import fetch_all

rows = fetch_all("SELECT Sno, Sname, Ssex, Sage, Sdept FROM Student")
print("学生总数:", len(rows))
for r in rows:
    print(r)