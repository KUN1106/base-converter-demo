# 进位制转换步骤演示器

> 一个把「转换过程」讲清楚的桌面演示程序：输入任意 2 / 8 / 10 / 16 进制数，
> 逐步画出**除基取余、乘基取整、按权展开、分组法**的每一步。

![主界面](docs/screenshots/01_dec_to_bin_div.png)

---

## 一、项目简介

本项目是《计算机与专业基础研讨》大作业的成果，用 Python + Tkinter 开发。

市面上的进制转换工具只给结果，教材上的竖式又是静态的。本程序把**每一步计算**都画出来：
当前在算哪一位、余数是多少、读数方向是朝上还是朝下，全部一目了然，适合课堂演示与课后自学。

**核心特点**

- 4 种进制（2 / 8 / 10 / 16）任意互转，支持小数与负数
- 自动选择最合适的算法，共 4 条转换路径
- 单步执行 / 自动播放 / 任意跳转
- 画布按步骤类型自动切换画法：除法竖式、乘法表格、权值方块、分组框
- 无限循环小数自动识别并标注近似值
- 深色 / 浅色两套外观，一键切换，适应不同的教室投影环境
- 核心算法与界面彻底解耦，24 个单元测试全部通过

---

## 二、安装与运行

### 2.1 环境依赖

| 项目 | 要求 |
|---|---|
| 操作系统 | Windows 10/11、macOS 或 Linux |
| Python | 3.8 及以上（自带 tkinter，**无需 pip 安装任何第三方库**） |

### 2.2 运行步骤

```bash
# 1. 克隆项目到本地
git clone https://github.com/KUN1106/base-converter-demo.git

# 2. 进入项目目录
cd base-converter-demo

# 3. 运行主程序
python main.py   # 需 Python 3.8+；Windows 下也可直接双击运行
```

> **方式二（推荐课堂演示）**：Windows 下无需安装 Python，直接双击本文件夹里的
> `进位制转换步骤演示器.exe` 即可打开程序（单文件，约 12 MB，首次启动需等待几秒解压）。
> 该文件由 `tools/build_exe.ps1` 打包生成，体积较大，不放进 Git 仓库。

> 也可以直接双击 `main.py` 运行。若提示缺少 tkinter，请重新安装 Python 并勾选 **tcl/tk** 组件。

### 2.3 运行测试（可选）

```bash
python -m unittest discover -s tests
```

预期输出 `Ran 24 tests ... OK`。

---

## 三、使用说明

1. 在「① 转换控制台」中填写数值，选择**源进制**与**目标进制**，点击「开始转换」（或按回车）。
   输入不合法时（如八进制里出现 `9`），数值框会描红，并在右侧说明原因。
2. 程序会生成步骤序列并停在**第 1 步**（思路说明）。
3. 点击「下一步」逐条推进；点击「自动播放」连续播放，速度由控制台右侧的「间隔」滑块调节（`空格` 可暂停）。
4. 左下角「步骤日志」列出全部步骤，**点击任意一行可跳转**；键盘 `←` / `→` 同样可以切换。
5. 不想自己想数字时，点「随机示例」会随机挑一组有代表性的转换。
6. 点击标题栏右上角的「浅色模式 / 深色模式」可切换外观，切换后停留在当前步骤。

**几个值得一试的例子**

| 输入 | 源 → 目标 | 看点 |
|---|---|---|
| `45.625` | 十 → 二 | 整数部分 6 次除法，小数部分 3 次乘法，正好讲完 |
| `101101.101` | 二 → 十 | 9 个权值方块逐个累加 |
| `1101101.101` | 二 → 八 | 3 位一组，注意小数点后那一组 |
| `2D.A` | 十六 → 二 | 1 位拆成 4 位，前导零会被去掉 |
| `0.1` | 十 → 二 | 无限循环小数，结果标 `≈` 与 `…` |
| `725` | 八 → 十六 | 两段式：先按权展开，再除基取余 |

---

## 四、运行截图

### 4.1 除基取余：十进制 45.625 → 二进制

![除基取余](docs/screenshots/01_dec_to_bin_div.png)

每做一次除法，商、余数、当前位都会更新；右侧竖排数字配合向上箭头，直观说明**余数要倒着读**。

### 4.2 乘基取整：小数部分 0.625 → 0.101

![乘基取整](docs/screenshots/02_dec_to_bin_mul.png)

绿色方框是每次取走的整数位，箭头向下，说明小数部分要**顺着读**。

### 4.3 按权展开：二进制 101101.101 → 十进制

![按权展开](docs/screenshots/03_bin_to_dec_weight.png)

每个方块上方是权值、下方是该位贡献的数值，底部实时显示累加结果。

### 4.4 分组法：二进制 1101101.101 → 八进制

![分组法](docs/screenshots/04_bin_to_oct_group.png)

以小数点为界，整数部分向左、小数部分向右每 3 位一组，组下方直接给出对应的八进制数字。

### 4.5 转换结果与无限循环小数

![转换结果](docs/screenshots/05_result.png)

![无限循环小数](docs/screenshots/06_approx.png)

`0.1` 在二进制下是无限循环小数，程序在 12 位后截断，并用 `≈` 与 `…` 明确标记这是近似值。

---

## 五、项目结构

```
base-converter-demo/
├── main.py                            # 程序入口
├── conversion_core.py                 # 算法层：解析、转换、步骤生成（无 GUI 依赖）
├── conversion_ui.py                   # 界面层：Tkinter 布局、画布绘制、交互
├── tests/
│   └── test_core.py                   # 24 个单元测试
├── tools/
│   ├── make_screenshots.py            # 开发用：自动生成运行截图
│   ├── make_concept_diagram.py        # 开发用：生成概念示意图
│   ├── make_icon.py                   # 开发用：生成程序图标
│   ├── build_exe.ps1                  # 开发用：PyInstaller 打包成 exe
│   └── ui_smoke_test.py               # 测试用：逐项检查界面操作
├── assets/                            # 图标源文件
├── docs/
│   ├── concept.png                    # 概念示意图
│   ├── UI_DESIGN.md                   # 界面设计说明
│   ├── GLOSSARY.md                    # 术语表
│   ├── TEST_REPORT.md                 # 功能测试报告
│   ├── ALGORITHM_NOTES.md             # 算法实现说明
│   └── screenshots/                   # 运行截图
├── Project_Requirements_and_Design.md # 需求与设计文档
├── AI_Prompts_Log.md                  # AI 结对编程记录
├── LICENSE                            # MIT
├── .gitignore
└── README.md
```

**模块职责**

| 文件 | 职责 | 依赖 |
|---|---|---|
| `conversion_core.py` | 解析输入、执行 4 种转换、生成 `Step` 列表 | 仅标准库 |
| `conversion_ui.py` | 根据 `Step.kind` 绘制画布、处理导航与交互 | tkinter |
| `tests/test_core.py` | 覆盖全部转换路径与边界情况 | unittest |

---

## 六、Git 协作记录

**仓库地址**：<https://github.com/KUN1106/base-converter-demo>
**访问权限**：公开（Public），无需登录即可查看

### 6.1 分支策略

采用 **feature branch + Pull Request** 的经典工作流：`main` 只存放可运行的稳定版本，
每个功能在独立分支开发，完成后发起 PR，由项目经理做 Code Review 后合并。

| 分支 | 用途 | 负责人 |
|---|---|---|
| `main` | 主分支，始终可运行 | 陶坤鹏 |
| `docs/requirements` | 需求与设计文档 | 沈延岬 |
| `feature/core-algorithm` | 四种转换算法与步骤生成 | 金睿玺 |
| `feature/ui-canvas` | Tkinter 界面与画布绘制 | 王天昊 |
| `feature/docs-media` | 运行截图与 README 美化 | 陶坤鹏 |
| `feature/ui-design-notes` | 界面设计说明与浅色外观截图 | 王天昊 |
| `docs/glossary` | 进位制术语表 | 沈延岬 |
| `docs/test-report` | 功能测试报告与界面测试脚本 | 张文婷 |
| `feature/core-note-fix` | 更正算法讲解文字，补充算法实现说明 | 金睿玺 |

### 6.2 提交记录

- `1ec7436 [陶坤鹏] chore: 初始化仓库结构，添加 .gitignore 与 MIT 协议`
- `b81b0ff [沈延岬] docs: 提交《项目需求与设计文档》v1.0`
- `ceb5757 [金睿玺] feat(core): 实现四种进制转换算法与步骤生成`
- `e840c28 [金睿玺] test(core): 补充 24 个单元测试，覆盖各转换路径与边界`
- `53e7107 [陶坤鹏] Merge pull request #1 from docs/requirements`
- `80226fd [王天昊] feat(ui): 搭建 Tkinter 界面、步骤导航与画布绘制`
- `01c4b86 [陶坤鹏] Merge pull request #2 from feature/core-algorithm`
- `81bd0c5 [王天昊] docs(ui): 在 README 中补充 Python 版本要求`
- `1ab2c39 [陶坤鹏] docs: 补充 Windows 双击运行提示`
- `879f7f1 [陶坤鹏] Merge branch 'feature/ui-canvas'：解决 README 运行说明的合并冲突`
- `3bdb2f2 [陶坤鹏] docs(media): 添加概念示意图与 6 张运行截图`
- `13227cf [陶坤鹏] Merge pull request #4 from feature/docs-media`
- `41ea63e [沈延岬] docs: 需求文档更新至 v1.2，补充 AI 提示词记录与开发工具脚本`
- `6e9bf0c [陶坤鹏] docs: 完善 README 的提交记录、冲突复盘与贡献者名单`
- `093781a [陶坤鹏] build: 添加应用图标与 PyInstaller 打包脚本，README 补充 exe 运行说明`
- `2a67235 [陶坤鹏] docs: 同步 README 的提交记录表`
- `0fe6b66 [陶坤鹏] feat(ui): 界面改版为深色 / 浅色双外观，补充输入出错提示`
- `7be6262 [陶坤鹏] docs: 设计文档更新至 v1.3，同步新界面的说明、截图与提交记录`
- `d24d5c7 [陶坤鹏] docs: README 补充仓库地址与访问权限，更正课程名称`
- `a286aea [王天昊] docs(ui): 补充界面设计说明与浅色外观截图`
- `6196f42 [陶坤鹏] Merge pull request #1 from feature/ui-design-notes`
- `b3d6e21 [沈延岬] docs: 新增进位制术语表`
- `fae1d1a [陶坤鹏] Merge pull request #2 from docs/glossary`
- `8cba1ac [张文婷] docs(test): 补充功能测试报告与界面冒烟测试脚本`
- `83f72c7 [陶坤鹏] Merge pull request #3 from docs/test-report`
- `f9b6e7b [陶坤鹏] docs: 按课程要求调整需求与设计文档的结构，README 同步分支与 PR 记录`
- `ee4f4be [陶坤鹏] docs: 更正设计文档中的课程名称`
- `01b2fec [陶坤鹏] docs: README 补全提交记录并完善冲突处理过程的描述`
- `8773695 [陶坤鹏] build: 打包脚本的输出文件名与实际交付的 exe 保持一致`
- `d510866 [金睿玺] fix(core): 更正乘基取整讲解中的进制名称，补充算法实现说明`
- `2c197b0 [陶坤鹏] Merge pull request #4 from feature/core-note-fix`

> 说明：前 17 条是开发阶段的提交，其中带「Merge pull request」的合并当时在本地完成，没有在代码托管平台上发起 PR。
> 之后王天昊、沈延岬、张文婷、金睿玺的改动通过平台上的 Pull Request 合并，编号 #1 至 #4 与平台一致（见 6.3）；
> 其余提交由项目经理直接提交到 `main`。

### 6.3 Pull Request 记录

代码托管平台上的 Pull Request 记录如下，四条均已合并到 `main`，四位组员各发起一条：

| PR | 发起人 | 内容 | 合并人 | 结论 |
|---|---|---|---|---|
| #1 | 王天昊 | `feature/ui-design-notes` → `main`：界面设计说明与浅色外观截图 | 陶坤鹏 | 通过并合并 |
| #2 | 沈延岬 | `docs/glossary` → `main`：进位制术语表 | 陶坤鹏 | 通过并合并 |
| #3 | 张文婷 | `docs/test-report` → `main`：功能测试报告与界面测试脚本 | 陶坤鹏 | 通过并合并 |
| #4 | 金睿玺 | `feature/core-note-fix` → `main`：更正算法讲解文字，补充算法实现说明 | 陶坤鹏 | 通过并合并 |

开发阶段的四次分支合并（需求文档、核心算法、界面、截图）当时在本地完成，没有在平台上发起 PR，
合并情况保留在提交历史的合并提交中。其中界面分支的合并出现了冲突，处理过程见 6.4。

### 6.4 一次真实的合并冲突

**冲突现场**：王天昊在 `feature/ui-canvas` 分支修改了 README 的运行命令，加了「需 Python 3.8+」的说明；
与此同时陶坤鹏在 `main` 上改了同一行，加了「Windows 可双击运行」的提示。
陶坤鹏先执行 `git pull` 同步最新代码，再合并 `feature/ui-canvas` 分支，Git 报错：

```text
CONFLICT (content): Merge conflict in README.md
Automatic merge failed; fix conflicts and then commit the result.
```

**冲突片段**：

```text
<<<<<<< HEAD
python main.py   # Windows 下也可以直接双击 main.py
=======
python main.py   # 需要 Python 3.8 及以上版本
>>>>>>> feature/ui-canvas
```

**解决过程**：

1. `git status` 确认只有 `README.md` 冲突；
2. 在 VS Code 中打开文件，手动识别 `<<<<<<<`、`=======`、`>>>>>>>` 三处标记；
3. 与王天昊沟通后确认：两条信息都有价值，合并为一行
   `python main.py   # 需 Python 3.8+；Windows 下也可直接双击运行`；
4. `git add README.md` 后执行 `git commit`，完成合并（见提交记录中的 `Merge branch 'feature/ui-canvas'`）。

**经验**：改同一份文档前先 `git pull` 同步；合并冲突不可怕，可怕的是不看 `=======` 两边内容就直接删一半。

---

## 七、团队分工与贡献者

| 成员 | 角色 | 主要贡献 |
|---|---|---|
| 陶坤鹏（2610250485） | 项目经理 | 组织领导、进度管理、Git 规范、分支合并与冲突解决、README |
| 金睿玺（2610250484） | 算法工程师 | 四种转换算法、步骤数据结构、24 个单元测试、算法实现说明 |
| 王天昊（2610250469） | UI / 交互设计师 | 界面布局、四套画布绘制、窗口自适应 |
| 沈延岬（2610250495） | 技术文档工程师 | 需求与设计文档、AI 提示词记录、测试整理 |
| 张文婷（2610250673） | 演示与测试 | 功能测试、Bug 追踪、整体测试和整理所有文件 |

---

## 八、开源协议

本项目采用 [MIT License](LICENSE) 开源，欢迎用于计算机基础课程的教学与演示。

```
MIT License

Copyright (c) 2026 陶坤鹏、金睿玺、王天昊、沈延岬、张文婷

Permission is hereby granted, free of charge, to any person obtaining a copy...
```

