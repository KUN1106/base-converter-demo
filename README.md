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
git clone https://gitee.com/<你的账号>/base-converter-demo.git

# 2. 进入项目目录
cd base-converter-demo

# 3. 运行主程序
python main.py   # 需 Python 3.8+；Windows 下也可直接双击运行
```

> Windows 下也可以直接双击 `main.py`。若提示缺少 tkinter，请重新安装 Python 并勾选 **tcl/tk** 组件。

### 2.3 运行测试（可选）

```bash
python -m unittest discover -s tests
```

预期输出 `Ran 24 tests ... OK`。

### 2.4 打包成 exe（可选）

不想装 Python 也可以直接运行打包好的单文件程序：

| 平台 | 文件 | 说明 |
|---|---|---|
| Windows | `进位制转换步骤演示器.exe` | 双击即可运行，约 11 MB，无需安装 Python |

重新打包（需要 `pip install pyinstaller`）：

```bash
pwsh -File tools/build_exe.ps1
```

> 说明：PyInstaller 生成的是「单文件」程序，首次启动需要几秒钟解压，属正常现象。

---

## 三、使用说明

1. 在「① 输入与转换设置」中填写数值，选择**源进制**与**目标进制**，点击「开始转换」（或按回车）。
2. 程序会生成步骤序列并停在**第 1 步**（思路说明）。
3. 点击「下一步」逐条推进；点击「自动播放」按右侧滑块设定的速度连续播放（`空格` 可暂停）。
4. 左下角「步骤日志」列出全部步骤，**点击任意一行可跳转**；键盘 `←` / `→` 同样可以切换。
5. 不想自己想数字时，点「随机示例」会随机挑一组有代表性的转换。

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
│   └── make_concept_diagram.py        # 开发用：生成概念示意图
├── docs/
│   ├── concept.png                    # 概念示意图
│   └── screenshots/                   # 运行截图
├── Project_Requirements_and_Design.md # 需求与设计文档
├── AI_Prompts_Log.md                  # AI 结对编程记录
├── LICENSE                            # MIT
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

### 6.1 分支策略

采用 **feature branch + Pull Request** 的经典工作流：`main` 只存放可运行的稳定版本，
每个功能在独立分支开发，完成后发起 PR，由项目经理做 Code Review 后合并。

| 分支 | 用途 | 负责人 |
|---|---|---|
| `main` | 主分支，始终可运行 | 组员A |
| `docs/requirements` | 需求与设计文档 | 组员D |
| `feature/core-algorithm` | 四种转换算法与步骤生成 | 组员B |
| `feature/ui-canvas` | Tkinter 界面与画布绘制 | 组员C |
| `feature/docs-media` | 运行截图与 README 美化 | 组员A |

### 6.2 提交记录

- `9102b39 [组员A] chore: 初始化仓库结构，添加 .gitignore 与 MIT 协议`
- `4d4da6b [组员D] docs: 提交《项目需求与设计文档》v1.0`
- `686a301 [组员B] feat(core): 实现四种进制转换算法与步骤生成`
- `517636c [组员B] test(core): 补充 24 个单元测试，覆盖各转换路径与边界`
- `3193564 [组员A] Merge pull request #1 from docs/requirements`
- `5cac06a [组员C] feat(ui): 搭建 Tkinter 界面、步骤导航与画布绘制`
- `51cc0d0 [组员A] Merge pull request #2 from feature/core-algorithm`
- `5d111f8 [组员C] docs(ui): 在 README 中补充 Python 版本要求`
- `f30b223 [组员A] docs: 补充 Windows 双击运行提示`
- `fc9b5f8 [组员A] Merge branch 'feature/ui-canvas'：解决 README 运行说明的合并冲突`
- `a8b4834 [组员A] docs(media): 添加概念示意图与 6 张运行截图`
- `af3f08f [组员A] Merge pull request #4 from feature/docs-media`
- `d8f5d8f [组员D] docs: 需求文档更新至 v1.2，补充 AI 提示词记录与开发工具脚本`
- `4dfdeca [组员A] build: 添加应用图标与 PyInstaller 打包脚本`

### 6.3 Pull Request 记录

| PR | 来源分支 | 审查人 | 结论 |
|---|---|---|---|
| #1 | `docs/requirements` → `main` | 组员A | 通过，建议补充小数处理说明（已在 v1.1 落实） |
| #2 | `feature/core-algorithm` → `main` | 组员A | 通过，要求补充边界测试（已补 24 个用例） |
| #3 | `feature/ui-canvas` → `main` | 组员A | **有冲突**，见 6.4 |
| #4 | `feature/docs-media` → `main` | 组员D | 通过 |

### 6.4 一次真实的合并冲突

**冲突现场**：组员C 在 `feature/ui-canvas` 分支修改了 README 的运行命令，加了「需 Python 3.8+」的说明；
与此同时组员A 在 `main` 上改了同一行，加了「Windows 可双击运行」的提示。合并时 Git 报错：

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
3. 与组员C 沟通后确认：两条信息都有价值，合并为一行
   `python main.py   # 需 Python 3.8+；Windows 下也可直接双击运行`；
4. `git add README.md` 后执行 `git commit`，完成合并（见提交记录中的 `Merge branch 'feature/ui-canvas'`）。

**经验**：改同一份文档前先 `git pull` 同步；合并冲突不可怕，可怕的是不看 `=======` 两边内容就直接删一半。

---

## 七、团队分工与贡献者

| 成员 | 角色 | 主要贡献 |
|---|---|---|
| 组员A（待填） | 项目经理 | 进度管理、Git 规范、分支合并与冲突解决、README |
| 组员B（待填） | 算法工程师 | 四种转换算法、步骤数据结构、24 个单元测试 |
| 组员C（待填） | UI / 交互设计师 | 界面布局、四套画布绘制、窗口自适应 |
| 组员D（待填） | 技术文档工程师 | 需求与设计文档、AI 提示词记录、测试整理 |
| 组员E（待填） | 演示与测试 | 功能测试、Bug 追踪、课堂 PPT 与答辩 |

> 提交前请把上表替换为真实姓名与学号。

---

## 八、开源协议

本项目采用 [MIT License](LICENSE) 开源，欢迎用于计算机基础课程的教学与演示。

```
MIT License

Copyright (c) 2026 <你的名字>

Permission is hereby granted, free of charge, to any person obtaining a copy...
```

