# V3 知识检索

按 `assets/connection-config.json` 的 private_knowledge 定位仓库。用认证过的 GitHub 工具读取仓库元数据，核对 owner、仓库 ID 与 Private。用配置中的固定 `registry_ref` 读取版本化 Registry；随后读取资产提交下的 Manifest、Adapter Registry、Asset Catalog 与命中分片。逐份核对 SHA-256。按原始来源和行号引用，长条目读完分页后才引用。

- A 通常先检索选中适配器的现行指导，再按业务、客户、商业模式、平台和目标细化。共享方法单独检索。B 继承 A 的 Registry/资产提交、Manifest 哈希、已用条目和原件定位。旧版运行继续用原来的记录。
- 2026-12-02.2 用 `buyer-expression-card-v1` 对照十字段，并读取 `buyer-expression-card-review` 核对实稿、卡片和正文证据。在商业插画读取 `illustration-v4-buyer-decision` 和 `illustration-v4-proof-boundaries`；在 AI 产品开发读取 `ai-product-v1-buyer-gates` 和 `ai-product-v1-maturity`。适用时以 `benchmark_reference_only` 查两域样稿的可迁移机制。两套校准作为本域表达标准，当前任务的产品、案例、权利与经营主张回本轮原件。委托成片留在 `ai-video`。
- 领域、适配器与项目范围不可混用。样例按明确状态读取，A01 为校准参考；AI 视频六条为候选；18 篇插画稿为编辑参考。历史资产需明确指定历史类别。公开平台机制、创作假设、报道样例和真实发后数据独立记录。
- 有独立项目访问授权时使用项目的受控来源。在普通共享知识仓中，项目级记录可用受信调用方预配置的 project scope 授权，查询参数本身不授予权限。项目目录不是访问边界。
- 命中条目登记来源链接、实际用法、出处和版本。新任务的 VERIFIED 快照须与包内固定的版本登记、资产提交和 Manifest 一致。状态记录 KB_NOT_CONFIGURED、KB_ACCESS_DENIED、KB_NO_MATCH、KB_HASH_MISMATCH 或 KB_VERSION_MISMATCH。保留本轮原件，未核验内容不得当证据。旧内置包继续服务历史运行及旧生产校验，不作为 V3 现行知识来源。
- ChatGPT 端如有已配置的 V3 MCP，先以 `knowledge_status` 核固定版本，再调用 `search_knowledge`、`read_knowledge`。也可用 GitHub 按固定引用检索。程序核验时，在 `CACHE/<full-commit>/<repository-relative-path>` 保留受权读取的原样文本，在 `CACHE/repository.json` 保存认证仓库元数据。运行 `scripts/search_verified_knowledge.py` 的 status/search/read。按 Manifest 准备调用者有权加载的分片。缓存只用于本轮任务。
- WorkBuddy 的旧配置及旧 Registry 继续按原路径工作。stdio 配置见引擎仓新版本 `knowledge-mcp/v3/README.md`。
