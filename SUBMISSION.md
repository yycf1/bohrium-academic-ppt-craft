# SUBMISSION — academic-ppt-craft（学术 PPT 生成与编辑, ppt-6ad93034）

## 好任务（这道题解决什么真实问题）

科研人员要反复把同一份材料翻译成幻灯片：组会、开题、答辩、评审。失败不是"生成不出 PPT"，而是生成出一份进不了真实流程的产物：数字抄错或按印象取整、图注与图对不上、模板被覆盖、母版被改坏、导出后字体丢失文字溢出、多轮修改后说不清哪版是交付版。本题把这条"论文→可讲、可核验、可编辑幻灯片"的链路做成可复跑的 Skill 任务，切中真实高频痛点，值得做。

## 好作品（方案怎么用，关键流程、输入输出、适用条件）

**academic-ppt-craft** 是一个七阶段流水线 Skill，核心架构是"两阶段 spec 驱动 + 证据闸门 + 保源渲染"：

1. **Phase 0 ingest**（`pp_ingest.py`）：读 case.json/task.md，盘点论文 PDF、模板 pptx、起始 deck，逐页提取论文文本，判定 build（从模板新建）/ adapt（编辑起始稿）双路线，落盘诚实的 result.json 骨架。
2. **Phase 1-2 规划**：模型只写一份纯文本 `slide-plan.json`（每页：叙事角色、一句话主张、≤5 条可讲短语、图引用、演讲备注、证据定位+逐字引文）——内容取舍、页序、信息密度全部在 spec 层完成，不碰 pptx 细节。
3. **Phase 3 证据闸门**（`pp_evidence.py`）：从 PDF 提取全部数字/图表编号/图注的"证据表"；校验 plan 中每个数字在源文里逐字存在（归一化仅去千分位/Unicode 负号，绝不四舍五入）、每个图/表引用真实存在、每条引文确实出现在所引页面。违规即退出码 2，必须改 plan 而非改证据。
4. **Phase 4 保源渲染**（`pp_build.py`）：复制模板/起始稿，经 layout 加页、只填 placeholder（保留首 run 格式，继承主题字体），从 PDF 裁图（raster 块→矢量聚类→caption 锚定三级启发式），放图时收窄正文框避让并在报告记录；adapt 路逐页替换并记录 old→new 编辑日志；页数超限从尾部裁并报告。绝不修改母版/版式/主题。
5. **Phase 5 导出校验**（`pp_export.py`）：soffice/外部转换器导 PDF→逐页 PNG，检查页数一致、标题文本存活、无空白页、字体清单；无转换器时诚实降级（不虚报通过）。
6. **Phase 6 汇总**：result.json 含 status（ok/partial/error）、页级证据映射、导出检查、不确定性、版本变更记录。
7. **迭代**（iteration-playbook）：所有修改走 plan→gate→rebuild，`versions/vN/` 快照 + `--diff-a/--diff-b` 页级 diff，可审计"每轮改了什么、为什么、如何回退"。

**输入**：case.json + 论文 PDF + 模板 pptx（或起始稿）；**输出**：可编辑 deck.pptx、页级证据映射、PDF/PNG 渲染证据、版本记录。
**适用条件**：文本可提取的论文 PDF（扫描件走 OCR 降级路）、python-pptx + pymupdf 环境。**明确不负责**：文献综述、科研绘图算法、文字润色、PPT 软件本身。
**异常处置**（failure-playbook 六类）：缺图→reference_only；位图→引原图不取数；槽位不足→就近 layout 记偏差；字体缺失→保留模板字体并记录替换对；页数超限→合并压缩记取舍；导出失败→交付可编辑件+诚实降级。

**最小调用示例**：`examples/minimal-example.md`（已标注为示意，非正式案例结果）。

## 好效果（对比与效果）

本地端到端测试三案例（`localtest/`，合成论文+真实模板，已随 GitHub 仓库公开）：

1. **build 案例**：闸门成功拦截三类探针——编造数字 72.3（number_not_in_source）、notes 与页内引用不存在的 Figure 7（figure_ref_not_in_source×2）；修正后全绿。视觉核验三轮，抓出并修复两个真实渲染 bug（placeholder xfrm 塌缩导致标题高度归零、图与正文重叠误判），最终渲染标题完整、图文无碰撞、页脚保留。
2. **adapt 案例**：编辑日志完整记录 old→new（草稿"62 to about 72"→论文逐字"62.4 -> 71.8 (+9.4)"），占位 bullet 替换为 PDF 裁剪的 Figure 2，导出检查全过。
3. **missing 案例**（无模板+引用缺失图）：降级 blank 16:9 并记录模板偏差；Figure 2 走 reference_only 不编造；无转换器时导出检查诚实标记 not_run。

相对基础 Agent 的增益点：基础 Agent 直接"读论文→写 pptx"，数字靠记忆搬运无机械校验；本 Skill 把数字/图表/引文全部置于逐字闸门之下，把模板合规变成"只填 placeholder"的结构约束，把迭代变成可 diff 可回退的版本链，把导出塌版变成显式检查项。这些能力（页序规划的 schema 化、模板槽位填充、图表裁剪与引用分级、局部编辑日志）是通用 Agent 稳定缺失的。

## 资源清单

- `SKILL.md`：入口（触发条件、七阶段流程、硬规则）
- `scripts/`：pp_ingest / pp_evidence / pp_build / pp_export（stdlib + python-pptx + pymupdf，无网络依赖）
- `references/`：slide-plan-schema、evidence-rules、template-playbook、iteration-playbook、failure-playbook
- `examples/minimal-example.md`：最小调用示例
- GitHub 仓库（见 GITHUB_URL.txt）：含 localtest 三案例夹具与复跑说明，他人可直接复用做题集

已知限制：图区裁剪为启发式（raster 块→矢量聚类→caption 锚定三级降级，方法记录于 build-report 的 uncertainty）；扫描 PDF 依赖环境 OCR 工具；渲染检查依赖 soffice/office-renderer 存在，缺失时诚实降级。
