---
name: spoken-script-engine
description: "为小红书、抖音和微信视频号策划选题、制作口播和对应执行卡。先核客户决策、购买理由与证据，再交 A 选题确认板或 B 完整稿、XLSX、真人与 H3 卡。适用于商业插画、AI 视频、本地体验及其他业务。"
---

# 口播稿引擎 3.8.2

执行《口播稿引擎完整系统指导书 V3》决策与营销表达专项。本包使用 3.6.1 生产校验核心，正式入口为 `scripts/run_pipeline_v3_6_1.py`。Chat 与 Work 共用本入口与同一固定知识版本。新 A 由入口自动启用校准 2，B 继承封存记录。有本轮信息卡时，在 `run_context.information_card_source_ids` 登记已读的原件 ID。执行本轮成稿或改稿先读[买方表达与信息卡校准](references/buyer-expression-calibration.md)。

1. **整理草稿并锁定资料。** 从本轮原件、产品或项目、客户当前决定与证据起步。分别记录可沿用原文、待改表达和待核事实。读取 [V3 执行合同](references/decision-workflow-v3.md) 和 [知识检索](references/knowledge-retrieval.md)。按客户付费购买的结果选择适配器。企业采购 AI 系统或工作流用 `ai-product-development`，委托剪辑、口播或数字人成片用 `ai-video`，委托图案研究、产品适配或系列开发用 `commercial-illustration`。
2. **先证明为什么值得选。** 分开做品类比较和具体项目比较。购买理由使用 `ADVANTAGE_VERIFIED`、`FIT_SUPPORTED` 或 `INFO_ONLY`。无授权、矛盾来源、缺证强推进入阻断或定点改题。每篇比较至少三个实质不同的入口。胜出入口须把原始特征转成条件明确的能力、差异或适配、客户收益、证据、购买理由和营销表达。系列按客户问题与观看回报去重。
3. **A 只交选题确认板。** 用 `intake --mode A --run-context` 和 `proposal`。板中展示目标客户、选题、根本需求、品类及项目理由、胜出切入、标题和前八秒方向、短正文兑现示例、证据边界及行动。用户确认号后执行 `select`。本轮明确授权直接成稿时，同轮完成决策和交接。修改方向用新 A revision。
4. **B 继承封存的选择。** `intake --mode B --handoff` 后按 `plan → draft → validate → export` 执行。九个成稿字段沿用，十字段展示中的选题取 A 的封存值。逐字保护整句或前缀锁。证据冲突、承诺漂移或含义改变退到对应上游。读取[完整成稿与 15 项验收](references/full-production.md)。已有封存旧版运行用原路径续做。
5. **逐篇放行。** 先按实际文案盲看封面、前八秒、正文、行动和评论，再对照资料与对应信息卡。引用 3–8 秒的具体增量、含证据原句的正文答案、Calling 中独立于动作的回报，并核评论变量和对应信息卡。保留原十五项和领域审核。工作底稿留在运行目录，用户看到指定文件、必要的证据边界和未验项。正式外部验证按实际结果登记。

AI视频V4.1、插画V2.0、Title Guide V4 与双标杆的既有领域校验继续按适用范围调用。封存的 v3.5.0、v3.5.1、v3.6.0 运行沿原入口复核。实际外部证据待取得时记录 `VALIDATION_PENDING`。
