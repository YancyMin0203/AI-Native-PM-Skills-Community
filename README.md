# AI-Native-PM-Skills · Community Edition

**社区版 1.0.0 · 面向产品经理、设计师、前端开发者与独立开发者的通用 AI 产品工作流。**

从需求到可运行原型，再到基线、回归与交付：用九项 Skills、十份模板和本地脚本，让任务范围、版本与验收证据可追踪。适合新功能分析、已有 HTML 局部迭代、参考图还原、组件治理及独立验收。

这是独立维护的社区版本。版本号单独演进，不代表其他版本的完整功能、历史实验或验证结论。仓库仅包含通用技能、模板、脚本和说明，不携带私人项目与实验记录，也不继承其他仓库的 Git 历史。

## 九项 Skills

| Skill | 用途 |
|---|---|
| `pm-workflow` | 按当前任务选择入口与专业技能 |
| `product-analysis` | PRD、页面状态、权限、数据契约与验收条件 |
| `visual-design` | 视觉方向探索与确认 |
| `html-first-design` | 可运行 HTML/前端实现及定向迭代 |
| `pixel-perfect` | 基线哈希、截图差分与视觉回归 |
| `design-system` | Tokens、组件契约及跨页一致性 |
| `figma-collaboration` | 按需设计协作与转换验证 |
| `product-acceptance` | 独立 UI、UX、业务及工程验收 |
| `production-delivery` | 工程化、发布候选与回滚交付 |

九项是任务能力，不是每次都要执行的九个步骤。已有确认源码时先锁定基线，再按授权范围修改。

## 安装与第一次使用

下载或解压本社区版，保留隐藏目录 `.agents`。推荐将九个技能文件夹安装到**实际产品工程**，不要把技能库当作产品工程。

在本包根目录运行 PowerShell（将示例路径替换为自己的已有工程目录）：

```powershell
.\install.ps1 -ProjectRoot 'D:\Projects\demo-product' -WhatIf
.\install.ps1 -ProjectRoot 'D:\Projects\demo-product'
```

安装只复制 `.agents/skills/` 中九个目录；任意同名目录已存在就停止，不覆盖。也可手动复制。组织禁止运行脚本时采用手动方式，不需要修改执行策略。`-WhatIf` 不写入目标工程。

安装后在目标工程中新开支持 Skills 的客户端会话，尝试：

```text
$pm-workflow 基于我的需求梳理 PRD 和页面状态，标出假设与未确认项。
$pm-workflow 这份 HTML 是已确认基线，只修改指定指标，先保留版本，再做回归。
$product-acceptance 检查这个模拟原型，分别说明视觉、业务与生产条件是否验证。
```

技能发现取决于客户端与版本，本包不保证所有模型或聊天网页都能自动安装、调度或执行。未识别时检查目录和 `SKILL.md`，或明确要求模型读取目标技能文件。普通聊天只发送仓库网址不等于安装；模型也必须实际能访问并读到文件。

按需将 `templates/` 文件复制到产品工程的 `docs/pm/`，填写后再确认。模板的 `DRAFT`、`approved: false`、空值与示例数据均不表示已通过。安装脚本不复制模板或 SOP；它们保留在下载目录供查阅。

## 脚本与自测

建议 Python 3.10+；依赖范围见 requirements.txt，本次实测环境见 [验证说明](docs/VALIDATION.md)。在本包根目录运行：

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r .agents/skills/pixel-perfect/scripts/requirements.txt
.\.venv\Scripts\python tests/validate_package.py
.\.venv\Scripts\python tests/smoke_test.py
.\tests\installer_test.ps1
```

依赖下载需要网络；自测仅使用临时目录与合成图像，不访问 Figma、浏览器或业务接口。安装测试使用临时工程，不安装到用户全局目录。完整命令、状态与解释见 [测试说明](tests/README.md)。

## 能力边界

- Skills 是模型可读取的工作规则，不内置模型服务、浏览器、Figma 权限、托管或生产系统。工具与账户需自行配置。
- 视觉脚本比较现有 RGB 图片，不截图、不自动修复。SSIM 达标仅说明约定的图像容差通过；严格 1:1 需要同条件下全部解码像素一致。
- 草稿协议、缺失或不同环境、非 PNG、尺寸不一致等只能标为 `UNVERIFIED`。环境 JSON 是使用者声明，脚本不核实其真实性。
- 目标区域改动是否符合需求，仍需文案、DOM、业务与交互检查。视觉 PASS 不等于产品验收或生产上线通过。
- 本包自测不证明模型自动调度、真实浏览器、Figma 转换、任意参考图还原或生产质量。人工行为用例在 [eval-cases.md](tests/eval-cases.md)，不伪称已执行。

## 文件导航

- [SOP](docs/SOP.md)：入口、门禁、基线与交付等级。
- `.agents/skills/`：九项可独立读取的技能与两个辅助脚本。
- `templates/`：十份通用项目模板。
- `tests/`：结构与公开内容检查、脚本与安装自测、人工行为用例。
- [CHANGELOG](CHANGELOG.md)、`VERSION`、`SHA256SUMS.txt`：版本及文件完整性。

## 许可与贡献

**本版本未添加开源许可证。公开可见不等于授权自由再分发、修改或商业使用。** 不应据此将项目宣传为 MIT 或其他开源授权项目；平台条款允许的行为与其他使用权应分别核对。许可决定由权利人确认，可考虑 MIT，确认后另行发布许可证与版本记录。

反馈请使用虚构的最小复现，不提交公司项目、原始业务证据、私人设计链接、账户信息或密钥。提交修改前运行公开内容检查与相应自测；新增使用范围或贡献条款须先由维护者明确。
