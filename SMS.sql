DROP DATABASE IF EXISTS student_course_db;
CREATE DATABASE student_course_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE student_course_db;

-- 1. 学生表
CREATE TABLE Student (
    Sno VARCHAR(20) PRIMARY KEY COMMENT '学号',
    Sname VARCHAR(20) NOT NULL COMMENT '姓名',
    Ssex VARCHAR(4) NOT NULL COMMENT '性别',
    Sage INT COMMENT '年龄',
    Sdept VARCHAR(20) COMMENT '所在系'
) COMMENT='学生表';

-- 2. 课程表
CREATE TABLE Course (
    Cno INT PRIMARY KEY COMMENT '课程号',
    Cname VARCHAR(40) NOT NULL COMMENT '课程名',
    Cpno INT NULL COMMENT '先修课号',
    Ccredit INT COMMENT '学分',
    CONSTRAINT fk_course_cpno FOREIGN KEY (Cpno) REFERENCES Course(Cno) ON DELETE SET NULL
) COMMENT='课程表';

-- 3. 选课表
CREATE TABLE SC (
    Sno VARCHAR(20) NOT NULL COMMENT '学号',
    Cno INT NOT NULL COMMENT '课程号',
    Grade DECIMAL(5,2) NULL COMMENT '成绩',
    PRIMARY KEY (Sno, Cno),
    CONSTRAINT fk_sc_sno FOREIGN KEY (Sno) REFERENCES Student(Sno) ON DELETE CASCADE,
    CONSTRAINT fk_sc_cno FOREIGN KEY (Cno) REFERENCES Course(Cno) ON DELETE CASCADE
) COMMENT='选课表';

-- 插入 Student 数据
INSERT INTO Student (Sno, Sname, Ssex, Sage, Sdept) VALUES
('95001', '李勇', '男', 20, 'CS'),
('95002', '刘晨', '女', 19, 'IS'),
('95003', '王敏', '女', 18, 'MA'),
('95004', '张立', '男', 18, 'IS'),
('95005', '王强', '男', 17, 'IS'),
('95015', '张三', '男', 20, 'CS'),
('95019', '李四', '男', 20, 'CS'),
('95020', '陈冬', '男', 18, 'IS');

-- 插入 Course 数据（注意先修课依赖顺序，先插无依赖或按主键顺序插入均可，MySQL 默认在语句级/事务级检查外键，但按依赖顺序更稳妥）
INSERT INTO Course (Cno, Cname, Cpno, Ccredit) VALUES
(2, '数学', NULL, 2),
(6, '数据处理', 2, 2),
(7, 'Java语言', 6, 4),
(5, '数据结构', 7, 4),
(1, '数据库', 5, 4),
(4, '操作系统', 6, 3),
(3, '信息系统', 1, 4);

-- 插入 SC 数据
INSERT INTO SC (Sno, Cno, Grade) VALUES
('95001', 1, 65),
('95001', 2, 88),
('95001', 3, 57),
('95001', 4, 79),
('95001', 5, 45),
('95001', 6, 90),
('95001', 7, 81),
('95002', 2, 90),
('95002', 3, 80),
('95002', 4, 55),
('95003', 2, 0),
('95019', 2, 66);