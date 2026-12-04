# 可重复验证

在仓库根目录使用安装了 requirements.txt 的 Python 3.10+ 环境：

```powershell
python tests/validate_package.py
python tests/smoke_test.py
.\tests\installer_test.ps1
```

validate_package 检查九项技能、模板格式、Markdown 本地链接、文件哈希和公开内容。内置规则是启发式检查，不能证明所有敏感信息都不存在；每次发布还需人工阅读全文、检查新增文件和最终上传清单。它只允许明确的发布文件，不以 .gitignore 代替审查。

smoke_test 使用临时合成图像、虚构环境和协议，验证图像门禁、路径边界及不覆盖行为。协议中的 approved 只用于测试算法，不代表真实项目批准。installer_test 使用临时工程验证预览、安装及冲突保护，成功或失败后删除本次临时工程。

真实产品工程示例（按实际文件名替换）：

```powershell
python .agents/skills/pixel-perfect/scripts/lock_manifest.py --root . --out evidence/baseline-manifest.json index.html assets/logo.svg
python .agents/skills/pixel-perfect/scripts/visual_compare.py evidence/reference.png evidence/candidate.png --protocol docs/pm/visual-protocol.json --reference-env evidence/reference-env.json --candidate-env evidence/candidate-env.json --out evidence/compare-001
```

基线清单与视觉输出目录不能已存在。视觉比较只读本地输入，输出退出码 0=PASS、1=FAIL、2=UNVERIFIED。非 RGB、非 PNG、尺寸不同、协议错误、环境缺失/不一致不签核。程序参数缺失等命令行错误返回非零且可能没有报告；缺少依赖时先安装依赖。不要将空目录或旧报告当作本次成功证据。

templates/environment.json 和 visual-protocol.json 使用 1280×720 示例；真实项目替换尺寸、区域和全部环境字段，确认协议后才能改 approved。定向修改用 mode: targeted，strict_pixel_equal: false，预先批准目标矩形与非目标容差。期望目标改变仍须业务/DOM 验证。

人工路由与行为用例见 eval-cases.md。自动化测试不证明模型遵循规则，也不证明客户端自动发现或生产环境能力。
