# Changelog

## 2.3.0

- **实机验收热修（`build_blueprint` 技能注册与易用性增强）**：
  - 修复 `build_blueprint` 未注册到 `VanillaSkills.handlers()` 导致 `mc_task_start` 报 `未知技能：build_blueprint` 的问题；同步支持 LLM 直接在顶层传入 `layers` / `palette` / `blocks` 与省略原点 `x/y/z`（自动取玩家身旁坐标）。
- **方向 A：基地管家与多轮自主挖矿循环**：
  - **语义分类自动收纳（`stash_items`）**：新增 `classify_item_category()` 将背包多余物品按 `ores` / `food` / `building` / `tools` / `misc` 语义归类，保留必要工具、护甲、火把、食物与圆石储备，自动记忆并复用本地 `storage_chest` 坐标（不向模型泄露坐标）。
  - **多轮自主挖矿循环（`mine_ore_loop`）**：串联 `mine_ore` → `return_home` → `stash_items` → `resupply` → 复用 `mine_shaft` 再次下矿，支持单任务最高 256 颗矿石 / 8 轮 / 3600 秒自主长循环。
  - **基地一键日常维护（`base_routine`）**：串联成熟作物收割补种、多余物资分类收纳与夜晚自动回床睡觉，支持 `dry_run` 预览。
- **方向 B：`.nbt` 原生结构蓝图、临时脚手架与视觉验收**：
  - 新增零依赖纯 Python Minecraft Structure Block `.nbt` 解析器（`mc_bridge/skills/blueprint_nbt.py`），`build_blueprint` 原生支持 `nbt_path`、`nbt_base64` 以及 `<plugin_data>/blueprints/<name>.nbt`。
  - `build_blueprint` 新增 `use_scaffolding=true` 自动临时脚手架垫高与建造后自顶向下自动拆除清理，以及 `verify_visual=true` 建后自动截图验收挂钩。

## 2.2.0

- **P2 Coach 半自动灰度进化与成功率仪表盘（Plugin `2.2.0`）**：
  - `CoachStore` 新增 `trial` 灰度试用状态、`start_trial()` 与最多 1 条灰度经验的受控检索注入；`record_lesson_outcome()` 在灰度样本 ≥3 且胜率 ≥70% 时自动转正为 `active`，样本 ≥2 且胜率 ≤35% 时自动淘汰为 `retired`。
  - `CoachEngine` 支持 `coach_auto_trial=true` 自动将高置信度（≥0.78）低风险反思经验推入灰度试用；`mccoach` 新增 `mccoach trial <id>` 与 `mccoach stats`（融合 `TaskMetrics` 真实完成率/达成率与低胜率告警）。
- **P2 跨维度安全护栏与模组容器生态适配**：
  - **下界 / 末地防呆护栏**：`find_and_sleep` 严禁在下界与末地用床（防床爆炸）；`mine_ore` 拦截末地虚空挖矿与下界误挖主世界深层矿；`_dig_to_layer` 禁止末地垂直下挖并在下界 `y <= 34` 岩浆海前止步；`combat` 在下界自动穿戴背包内的金质护甲（防猪灵仇恨）。
  - **模组容器扩展**：`CONTAINER_BLOCKS_QUERY` 统一扩展至 `shulker_box`、`cabinet`、`basket`、`drawer`、`crate`、`item_vault` 等主流模组容器（兼容农夫乐事、机械动力、储物抽屉等整合包）。

## 2.1.0

- **P0 挂机稳定性与采矿后勤闭环（Mod `1.1.0` + Plugin `2.1.0`）**：
  - **客户端断线自动重连（Mod `1.1.0`）**：`BridgeConfig` 新增 `autoReconnectServer` / `autoReconnectDelaySeconds` / `autoReconnectMaxAttempts`，遭遇 `DisconnectedScreen` 时按指数退避自动重连原多人服，并在 `hello.capabilities` 中宣告 `auto_reconnect`，衔接 Python 侧断线恢复闭环。
  - **深层采矿全自动后勤**：`_ensure_pickaxe` 支持地下缺木棍时自动由原木/木板现搓木棍与工作台补镐；新增 `_place_mine_torch_if_dark()`（暗处 `block_light <= 4` 自动插火把）与 `_manage_mining_inventory()`（空位 ≤ 2 自动清理多余杂石并保留圆石储备）。
  - **任务队列级联取消显式反馈**：`RuntimeMixin` 在前置任务失败触发队列级联取消时，为每个被取消的下游任务补记 `task_metrics.jsonl` 指标、写入 `cancelled_dependents`，并即使前置为静默短任务也主动通知主人/触发重规划。
- **P1 战斗微操、蓝图建造与矿井复用**：
  - **战斗与生存微操强化**：`combat()` 新增苦力怕近身（≤5.5 格）主动撤退与举盾防御、自动装备副手盾牌、远程敌怪举盾接近与弓箭中距离射击、着火/落岩浆自动水桶自救（下界自动跳过）。
  - **结构化蓝图建造（`build_blueprint`）**：新增 `L2Opcode.BUILD_BLUEPRINT`，支持 `blocks` 与 `palette + layers` 两种 JSON 蓝图（含 `check_only` 材料核验）、自底向上逐层自动靠近放置并自动登记建筑保护区。
  - **深层矿井入口记忆复用**：`mine_ore` 成功深层下挖后将安全入口持久化写入本地 `MemoryStore`（`kind="mine_shaft"`，坐标不入模型），后续深层挖矿优先复用周边 48 格内的既有安全矿井入口。

## 2.0.2

- **深层采矿与自主返程稳定性升级（Plugin `2.0.2`）**：
  - 修复 `_dig_to_layer` 下挖前未居中对齐导致角色碰撞箱挂住邻块边缘超时、以及在高空遇异常时静默返回并开始地面扫矿的问题；新增 `_align_over_cell()` 居中校准，按洞穴/浅层障碍分类处理。
  - 修复 `_relocate_shaft` 在实心岩层与斜坡地形无法绕开虚空、流体及 `magma_block` 等危障方块的问题：新增确定性 1×2 水平掘进 `_step_horizontal_tunnel()` 与斜坡地面回退，并支持 `_prepare_dig_site` 在受阻矿井中横向突围。
  - 升级深层采矿支线探索（`_gather_deep_branches`）：到层后如局部扫描未凑齐目标量或单轮 180 秒窗口超时，在总预算内自动续采并水平支线掘进。
  - 强化 `_ascend_to_surface` 阶梯爬升返程：新增 `_clear_ascend_cell()` 校验头顶/前方流体并清理掉落沙砾，全向阶梯受阻时自动横向穿巷脱困；同时为 `return_to()` 新增超过 28 格自动按 ≤24 格分段航点接力，解决地表长距离返程触发 32 格导航上限的问题；同步修复 `Coach` 首次重启后任务终态延迟初始化跳过复盘的问题。

## 2.0.1

- **实机验收热修（Mod `1.0.1` + Plugin `2.0.1`）**：
  - 修复 Java Mod `SurvivalActions.stopBaritone()` 兜底分支误写递归调用导致在 Baritone 混淆环境下触发 `StackOverflowError` 的问题。
  - 修复 `CoachStore.retrieve_lessons(scope="")` 仅查 `global` 导致具体任务 scope 的生效经验无法注入通用对话轮次的问题，打通注入后胜率统计闭环。
  - 修复 `mc_plan` 汇总未将单步 `goal_outcome="unmet"` 计入降级的问题（含 `unmet` 步骤时计划整体正确降级为 `partial` 或 `unmet`）。

## 2.0.0

- **Phase 5：工具面收敛与 MCP Server 平台化**：
  - 新增 `tool_profile=compact` 精简工具面（收敛至 14 个核心高内聚工具），与既有 `simple`（29 个）与 `full`（78 个）完全兼容。
  - 新增 [mc_bridge/mcp_server.py](mc_bridge/mcp_server.py)（`McBridgeMcpAdapter` + `build_fastmcp_server()` + `python -m mc_bridge.mcp_server` CLI）：
    - 暴露 5 个脱敏只读 **MCP Resources**（`mc://status`、`mc://inventory`、`mc://memory/places`、`mc://tasks/active`、`mc://coach/playbook`）。
    - 暴露 12 个收敛后的核心 **MCP Tools**（支持 `stdio` 与 `streamable-http`）。
  - 新增 [docs/mcp.md](docs/mcp.md) 使用文档与 [tests/test_mcp_server.py](tests/test_mcp_server.py) 回归测试。

## 1.9.0

- **Phase 4：Coach 离线教练反馈学习系统（`mc_bridge/coach/`）**：
  - **客观奖励函数（`reward.py`）**：基于真实 `goal_outcome`、完成比例、耗时、掉血、撤离与重试次数计算标准化奖励 $R \in [-1, 1]$。
  - **Playbook + 胜率淘汰 + 隐私脱敏（`store.py`）**：本地 SQLite `coach.db`（WAL + `0600`），全部内容经 `privacy.redact_text()` 脱敏并拒绝含坐标规则；每轮最多检索 Top-3 生效经验，持续跟踪注入后胜率并在表现差时自动淘汰。
  - **Bug 隔离队列（`code_issues`）**：`code_or_env_bug`（含确定性报错快筛与 LLM 归因）自动隔离进缺陷队列，绝不污染 Playbook 提示词。
  - **多路径 Bandit & 宏沉淀**：提供 UCB1 `rank_arms()` 与高分 `mc_plan` 宏模板记录。
  - **主人私聊快捷命令 `mccoach`**：支持查看复盘摘要、`mccoach approve <id>` / `retire <id>` / `teach <scope> <规则>` / `bugs`。

## 1.8.0

- **Phase 3：Mod `1.0.0` 重构与 Protocol 4 事件推送化**：
  - **Protocol 4**：
    - `hello.capabilities` 升级为 JSON 数组，并新增 `operation_events` 能力；Python 侧通过 `parse_capabilities()` 同时兼容 Protocol 4 数组与 Protocol 3 逗号字符串。
    - 客户端 `SurvivalActions` 在长动作阶段变化和终态时主动推送 `operation_progress` / `operation_done` 事件；Python 侧 `BridgeServer.wait_operation()` 零延迟唤醒 Future，旧 Mod 自动退回 0.3s 轮询。
  - **Java Mod 健壮性与配置化（`1.0.0`）**：
    - 独立拆出 `OperationJob.java`，承载动作状态与阶段快照。
    - 将硬编码的 `HUNTABLE` 迁入 `BridgeConfig.HUNTABLE_ENTITIES`（`huntableEntities`），任何整合包均可在配置文件中扩展猎物白名单。
    - `SafeNavigation.cancelBaritone()` 优先通过 Baritone API 反射取消路径，避免 `sendChat("#stop")` 泄漏到多人服公屏。
    - 握手 `version` 自动读取 Mod 元数据，清理 `survival-20261101` 调试残留，下行 WS 帧上限由 64KB 放宽至 512KB。

## 1.7.0

- **Phase 2 模块化重构（行为零变更）**：
  - 新增 `mc_bridge/` 核心引擎子包，将原 4,518 行的 `skills.py` 按领域拆分为 `mc_bridge/skills/`（`common`、`base`、`gathering`、`production`、`building`、`farming`、`mining`、`survival_ops`），根目录 `skills.py` 保留为 100% 兼容 Facade。
  - 从 `main.py` 剥离 `mc_bridge/context.py`、`mc_bridge/server.py`（`BridgeServer` / `QueuedTask` / `classify_goal_outcome`）与 `mc_bridge/runtime.py`（`RuntimeMixin` 任务调度、计划执行、恢复与破坏保护），`main.py` 瘦身超过 2,000 行。
  - 新增 `mc_bridge/async_memory.py`（`AsyncMemoryStore`），通过 `asyncio.to_thread` 封装 SQLite 读写，为后续 Coach 与 MCP Server 提供非阻塞记忆访问。

## 1.6.7

- 修复 `intent.py` 矿石关键词匹配顺序问题：「用铁镐挖石头」「用钻石镐挖煤」不再因工具名包含金属字而被误判为挖铁/挖钻石。
- `intent.py` 打猎意图补充模组猎物别名（青鹭、野猪、蕈猪、雪猪、鸭、朱鹮、乌鸦、松鼠、雪貂、红尾鼬、靴鼬、鳗鱼）。
- `chat_policy.py` 补齐 `打猎/狩猎/猎取/菜地/田块/开田/开垦` 动作关键词，并抽取 `is_memory_question()` 供 `main.py` 复用，修复两处正则漂移（`昨晚` 漏判）。
- 安全加固：`BridgeServer._check_token` 默认仅接受 `Authorization: Bearer`，关闭 `?token=` 查询参数认证（新增 `allow_query_token=false` 兼容开关）；移除 `task_update` 空分支。
- 同步更新 `README.md` 与 `protocol.md` 的 `1.6.x / 0.9.x` 兼容矩阵和 `capabilities` 说明。

## 1.6.6

- 修复 `farm_plot harvest` 在密集田块和离田较远时 0 收割的问题：
  - 收割/补种前先走进田块，避免超过 `inspect_block` 的 16 格范围后把整片田误判为“不是作物”。
  - 导航站位改为使用耕地上方的空气格（`ceil(feet_y)`），不再把目标定在耕地方块内部；失败时依次尝试多个相邻站位，并 `align` 到站位中心。
  - 对齐客户端 `safeMiningCell` 的承重判定：按玩家碰撞箱与作物格的重叠范围排除脚下/半格站位，不再只比较脚下方块坐标。
  - 挖掘前检查作物是否真的可见；被相邻作物挡住时换站位，不再直接报 “block is not visible”。
  - 收割后同时拾取作物和种子；补种使用面向耕地的独立站位检查，并在客户端确认超时后复查上方是否已经长出作物，避免把已成功补种误判为“plant space is occupied”。
  - `plant` 同样改为从相邻站位补种，支持被水渠/围栏分割的不规则田块。
- 实机验证：farm-1 一次收割 6 格并补种 6 格；farm-2 重建为 24 格小麦 + 4 格水，补种 2/2 补齐空地，收割 1/1 并补种 1/1。
- 客户端 Mod 无改动，仍为 0.9.2；全量 465 项测试通过。

## 1.6.5

- 修复 `smelt` 把熔炉空槽的 `minecraft:air` 当成“有物品”，导致新熔炉一直报“有未取出材料”，无法开始烧炼的问题。
- `smelt` 打开熔炉前先对准熔炉，并在容器打开/读取失败时重试，减少因界面未确认导致的误判。
- 实机验证：单机测试世界用刷怪蛋生成牛，`hunt` 成功击杀并拾取 10 个生牛肉，`smelt` 烧出 10 个熟牛肉。
- 全量 460 项测试通过。

## 1.6.4

- `hunt`/`_pickup_near`/`mc_pickup` 拾取掉落物时只扫描 `minecraft:item`，避免仙灵等实体占满扫描上限，肉类掉在地上却没被捡起。
- `farm_plot harvest` 先站到相邻格再挖作物，修复站在作物格内被“below-feet”安全检查拒绝的问题；收割补种增加最多 3 次重试，并在结果里返回失败原因。
- `explore` 增加箱子/木桶扫描，便于找补给。
- `craft` 失败或结束后统一关闭残留界面。
- 全量测试待发布前执行。

## 1.6.3

- `hunt` 按具体实体类型扫描，避免通用实体列表被仙灵等无关实体占满而漏掉猎物。
- 新增模组猎物：鸭、鸬鹚/朱鹮、乌鸦、松鼠、雪貂/红尾鼬/靴鼬、鳗鱼；对应的 `fowl`、`rawmeat`、`unagimeat` 都能烤熟。
- 状态接口新增 `biome`，方便确认当前群系并选择合适猎物。
- `hunt` 的肉类计数改为统计背包里所有可猎物的生肉，不再只统计本次猎到的种类。

## 1.6.2

- `hunt` 支持模组动物：`genshin_nature:azurecrane`（青鹭）、`boar`（野猪）、`shroomboar`（蕈猪）、`snowboar`（雪猪）。
- 青鹭掉 `genshin_nature:fowl`，可烧成 `cookedfowl`；野猪/蕈猪掉 `rawmeat`，烧成 `cookedmeat`；雪猪掉 `chilledmeat`，可先烧成 `rawmeat` 再烧成 `cookedmeat`。
- `hunt` 的 Java 目标筛选放宽到白名单 `LivingEntity`，仍排除幼崽、已驯服宠物和玩家；不会攻击村民。
- `hunt` 增加 `meat_target`（按生肉数量停）、`search` 和 `search_rounds`：附近没有猎物时按方向走 48 格再扫描，避免只在基地附近打转。
- 实机验证补充：东/南方向 32 格内只有明亮仙灵，无原版动物；因此增加海滩/河流常见的青鹭作为肉类来源。

## 1.6.1

- `farm_plot` 的 `plant`/`harvest` 现在返回 `requested`、`collected`、`partial`、`skipped` 和跳过原因；实机在 3 块不规则菜地上一次补种 14 株小麦成功，跳过 9 格会明确说明“已占用/无法接近”。
- `farm` 也补充 `requested`/`partial`/`collected`，计划汇总能正确区分“完成但数量不足”。
- `hunt` 对 12 格外的猎物改用 `return_to` 接近，超过 28 格的目标先跳过，避免安全导航 32 格限制导致的重复失败；攻击距离阈值放宽到 3.3 格，减少“只差一点却不去打”的情况。
- `hunt` 击杀后等待掉落并二次拾取；如果击杀成功但没有捡到肉，结果改为 `partial` 并报告“没有拾取到肉类掉落”，不再误报 `fulfilled`。
- 实机验证：不规则田块发现 14/24 格两块田、补种 14 株小麦；`hunt` 成功击杀 1 头猪（掉落被围栏挡住未拾取，已按 partial 报告）；`resupply(food=8)` 识别 10 个面包=50 点，目标 40 点，正确判定无需行动。

## 1.6.0

- **A. 自主收集食物**：
  - `resupply` 改为按**饱食度点数**计算缺口，不再把 16 根胡萝卜和 16 个面包当成一样。
  - `farm` 支持小麦、胡萝卜、土豆、甜菜根，按作物年龄判断成熟，并补种对应种子。
  - `resupply` 会先翻附近箱子/木桶取出现成食物，再收现有作物、烤土豆/烤肉、做面包；仍不够时尝试向村民购买面包/烤土豆。
  - 新增 `ensure_food` 内部流程：食物箱 → 现有农田 → 烹饪/烘焙 → 村民交易，返回实际点数、动作和缺口。
- **B. 定时自主食物补给**：
  - `survival.py` 在 `defend/full` 模式下，当饱食度低、几乎没有可吃食物、无主人任务、无敌人时，自动入队 `resupply`。
  - 新增 `auto_food_resupply`、`auto_food_resupply_food`、`auto_food_resupply_min_food`、`auto_food_resupply_cooldown_seconds` 配置；默认 30 分钟冷却，失败不会反复刷屏。
- **C. 不规则田块**：
  - 新增 `farm_plots.json` 本地田块记忆：每块田是**格子集合**，不是矩形；支持 L 形、缺角、梯田和水渠，并能记录每格作物。
  - 新增 `mc_farm_plot` / `farm_plot` 技能：`discover` 自动把相邻耕地聚成不规则田块，`status` 统计成熟/未熟/空地/水源，`harvest` 收割并补种，`plant` 补种，`create` 支持 `cells` 或 `mask`（`#` 作物、`~` 水、`.` 跳过）开垦不规则形状，`list/forget` 管理记忆。
  - `resupply` 会优先收割已记录的田块，再回退到半径扫描。
- **D. 打猎**：
  - 新增 `mc_hunt` / `hunt` 技能：猎取成年牛、猪、羊、鸡、兔，避开幼崽、已驯服宠物和村民，拾取生肉后可回家用熔炉烤熟。
  - Java mod 新增 `hunt` 动作，只接受白名单被动动物；`scan_entities` 增加 `passive/baby/tamed` 字段；mod 版本升至 `0.9.0`。
  - 钓鱼需要单独的客户端收杆状态机，作为后续扩展保留；本次先打通打猎这条即时肉类来源。
- 工具总数从 76 增至 **78**（`mc_farm_plot`、`mc_hunt`），测试总数 448。

## 1.5.14

- `gather` 新增沙子/红沙支持：识别 `sand`、`red_sand` 及“沙子/沙”别名，普通扫描为空时回退到 `scan_blocks` 按 `sand,red_sand` 查找，并在库存统计里合并两种沙子。
- 意图识别新增“挖 N 个沙子”，会生成单个 `gather(resource=sand)` 任务，不再误判成其他采集目标。
- `craft_item` 支持可选 `table_pos=[x,y,z]` 指定工作台；`_ensure_table` 会优先使用指定工作台，其次扫描 12 格内工作台，再回退到 16 格 `scan_blocks(crafting_table)`，最后才尝试自己制作并放置工作台。
- 工作台附近没有可用站位时会再尝试直接接近工作台本体；制作工作台失败时返回明确原因，不再只报“附近没有可采集的目标”。
- `mc_plan` 增加同步骤计划去重：已有相同计划在运行/排队时直接返回原 task_id，不再出现“回执说队列已满、实际已经在跑”的矛盾提示。
- 计划汇总现在会把“执行完成但数量不足”的步骤（如只挖到 8/12 个沙子）标记为 `partial`，并在结果里增加 `partial_steps`；计划整体按 `partial` 汇报，不再误报 `fulfilled`。
- 实机验证完整链路：109 个矿物存入木桶 → 回家取工作台路径 → 合成铁锹 → 去沙地挖到 32 个沙子 → 自动回家；计划 3/3 完成，最终背包确认 `minecraft:sand ×32`、`minecraft:iron_shovel ×1`。

## 1.5.13

- 新增 `mc_plan`：多步骤命令一次提交为顺序计划，最多 8 步；不再让 agent 完成第一步后停下等主人催。
- 计划步骤默认失败即停止，可对单步设置 `continue_on_failure=true`；挖掘失败时仍可继续执行回家步骤，最多保留已有成果。
- 计划作为单个任务运行，中间步骤不再逐条发通知，只在计划完成/部分完成/失败时统一汇报一次。
- 增加计划检查点：断线重连后从下一步自动继续，而不是从头重跑。
- 新增确定性计划测试平台 `tests/test_plan_continuity.py`，覆盖顺序执行、必需步骤失败、可选步骤失败继续、断线续跑。
- 聊天工具策略和提示词改为优先使用 `mc_plan`；工具总数由 75 增至 76。

## 1.5.12

- `mine_ore` 下挖前会检查脚下是否是安全可挖的自然地面；如果脚下是耕地、石砖、半砖、悬空或没有支撑，会在 12 格内寻找最近的可挖落脚点并先走过去。
- 找不到可挖地面时返回明确错误，不再静默转去 `gather` 探索并最终只报“附近没有可采集的目标”。
- `_dig_to_layer` 遇到残留界面会先关闭再重试；遇到不可破坏地面、悬空或不可见方块会明确报告“向下挖掘受阻”。
- 狭窄竖井中没有工作台时，会先合成工作台再尝试垫到脚下，提高无镐自动恢复的成功率。
- 青金石任务继续使用独立采矿预算和自动进食。

## 1.5.11

- 修复合成过量：打开工作台时库存状态刷新有延迟，旧循环反复读取到旧数量，导致“合成 2 把铁镐”实际合成了 8 把。
- 合成循环现在使用客户端返回的实际产出累计，不再单纯依赖轮询库存；每次只补差额，避免重复开合配方。

## 1.5.10

- 新增 `mc_goto(strict=true)`：精确走到指定坐标，不再自动改到最近站位，适合已知可站立但解析器会偏开的挖矿点。
- 采矿/采集/隧道/回家前会自动关闭残留的背包或合成界面，避免 `close the current screen before digging` 被吞掉后变成“附近没有可采集的目标”。
- 青金石全链路实机通过：下挖到 y=1、采到 23 个青金石、自动回床，途中自动进食。

## 1.5.9

- 增加 `break_budget_per_mining_action`（默认 32）：`mine_ore`/`gather`/`tunnel_to`/`return_home` 单次寻路可破坏更多方块，解决深层矿脉在 8 格动作预算内无法接近的问题；普通动作仍为 8。
- 采集矿石时会在挖掘后主动拾取，并重试等待掉落物生成；隐藏矿脉会先破开相邻方块再重试，连续失败阈值提高到 12，避免只卡在最近一个矿点。
- 修复床被误登记为容器保护区后导致无法回家的问题：容器保护半径改为 0，并在回家时自动移除中心是床的错误保护区。
- 回家任务在爬升后重新计算距离，若仍无路会再尝试短隧道，而不是沿用出发时的远距离判断。
- 铁镐在狭窄竖井里耗尽时，会尝试跳起把工作台垫到脚下，再合成新镐，避免卡死在矿层。
- 客户端重连自动续跑窗口从 120 秒放宽到 300 秒，覆盖客户端重启和加载时间。
- 同一轮对话中的任务若前一个已失败/取消，不再继续依赖它，避免失败任务阻塞后续挖掘。

## 1.5.8

- 矿物支持扩展到煤、铁、铜、金、红石、青金石、钻石、绿宝石；`mine_ore` 会按矿种下挖到对应矿层，再做 16 格范围扫描。
- 按任务类型配置破坏预算：普通移动仍为 64，`gather`/`tunnel_to` 128，`mine_ore`/`return_home` 640，避免深层采矿中途预算耗尽。
- 同一轮对话中提交的多个任务会自动按时间顺序串行依赖，不再按优先级互相抢占，避免“先回家再挖矿”。
- 深层采矿改为先下到矿层再扫描，不再在基地附近先探索导致走回家；采矿失败也不会在安全状态下自动回家。
- 自动进食阈值默认提高到 12；任务进行中由监督器请求、任务技能在安全点实际进食，解决忙碌时完全不吃饭的问题。
- `return_home` 增加沿现有楼梯/房间上行的尝试、逐级清理天花板、洞穴垫脚石和工具耐久检查；回家任务同样使用独立破坏预算。
- 客户端重连后会在安全条件下自动续跑中断的采矿/回家/隧道/采集任务，最多连续恢复 2 次；低血或有敌人时不恢复。
- 修复 `mc_goto` 将远处目标解析成当前站位后仍报告成功的问题；清理调试输出。

## 1.5.7

- `mine_ore` 支持红石：会先找暴露矿脉，找不到时自动向下挖竖井到红石层，再扫描并采集。
- `mine_ore` 现在可以在任务结束时自动 `return_home`；采矿失败也会尽量先回家，避免把角色留在深井里。
- 意图分类优先识别“挖红石然后回家”，生成单个 `mine_ore(return_home=true)` 任务，不再被“回家”关键词截走。
- 新增 `break_budget_per_mining_task`（默认 320），只用于深层采矿和回家任务；普通移动仍保持 `break_budget_per_task=64`。
- 修复红石物品计数，确保挖到的红石粉能被正确识别。

## 1.5.6

- 新增可靠技能 `tunnel_to`：最多 32 格、垂直差 12 格以内的有界挖掘接近；分段续挖，到达后再次核对距离。
- 新增可靠技能 `return_home`：优先读取结构化家床记忆并走可用路线；无路时从地下向上挖出地表再导航，失败还会尝试近距离有界隧道。
- `tunnel_to` / `return_home` 同时暴露为 L2 opcode、LLM 工具和任务队列动作，并加入聊天工具策略。
- 工具总数由 73 增至 75，新增对应单元测试。

## 1.5.5

- 烧炼前检查熔炉已有产物；已有铁锭会直接回收，不再报“熔炉里有材料/输出”。
- 烧炼结束后若背包产物不足，会检查熔炉周围 3 格内的木桶/箱子/漏斗并回收差额，兼容漏斗自动抽取产物。
- 只取目标数量，且不会清空远处仓库。

## 1.5.4

- 新增实体敌对分类忽略列表：默认把 `genshin_nature:luminousseelie`（明亮仙灵）排除出 hostile、自动战斗、撤离和生存事件。
- Mod 0.8.1 支持 `nonHostileEntities` 客户端配置；插件侧 `auto_survive_ignore_entities` 同时兜底旧 Mod 的状态列表。

## 1.5.3

- 修复 `mc_task_start(opcode=smelt)` 被拒绝的问题，兼容映射到 `smelt_item`。
- 熔炉已经在交互距离内时不再强制寻路到站位；目标在上下层时允许受控挖掘接近，避免地下室熔炉接近超时。
- 32 个粗铁烧炼任务使用 900 秒预算，覆盖 4 批、每批 8 个的客户端限制。

## 1.5.2

- 撤离未确认到达时只进入 5 秒短冷却，允许继续尝试撤离；确认到达后才进入 15 秒接战冷却。

## 1.5.1

- 自动撤离后增加 15 秒接战冷却，避免刚撤又立刻回头打；战斗超时或目标超出拴绳半径也进入冷却。

## 1.5.0

- 新增轮询 + 事件推送的自动生存监督器：低血/低饱食/敌人靠近时按 `off/notify/defend/full` 模式处理。
- 自动进食复用安全食物选择；自动战斗支持 14 开战、6 继续、4 强制撤离，并允许对 2 血以内的单个残血目标补刀。
- 自动战斗默认躲避苦力怕、凋灵、监守者、末影龙和末影人，限制同时目标数与追击半径。
- 生存事件通知只发主人私聊，不写入坐标、世界标识或群聊；没有私聊路由时只记本地日志。
- Mod 0.8.0 增加 `survival_events` 能力，在血量/饱食/敌人变化时推送轻量事件；旧 Mod 自动退回轮询。

## 1.4.5

- 生成请求会移除人格里的主人 QQ；主人身份改由应用层标记传递，不再依赖提示词中的号码。
- 引用列表、系统提醒等上下文中的主人 QQ 会分别替换为“主人”或“用户”，非主人请求也能避免从引用中看到号码。
- 人格中的模型别名不再包含模型名。

## 1.4.4

- 已脱敏旧文档执行 v5 迁移，重新标记为 `active`/`model_safe`，恢复第一人称经历和成长画像来源。
- 重激活只使用已脱敏正文和摘要，不恢复原始坐标或私聊原文。

## 1.4.3

- MC 私聊短期历史在写入和读取时都会脱敏坐标；已有 `short_history.json` 在加载时自动清理坐标。
- 短期历史不再持久化精确游戏坐标，只保留 `[坐标]` 占位。

## 1.4.2

- A08：主人私聊查询只把主题摘要送入嵌入/重排，不再发送私聊原文。
- 坐标脱敏增加 Python 字典形式 `{'x': ..., 'y': ..., 'z': ...}`；旧文档执行 v4 重扫。
- 线上代理审计确认嵌入/重排请求中坐标、世界标识、私聊原文出现次数为零。

## 1.4.1

- 白名单群 `mc_memory` 查询按 `shared_memory_group_max_results` 限制条数（默认 2），地点历史限制 2 条。
- 群聊只读查询不再提示“看本地坐标卡片”，也不再返回或编造精确坐标。
- 群聊永久只读不变：不能写入、复核、删除、分享地点或控制游戏。

## 1.4.0

- 新增本地结构化记忆库 `memory.db`：地点状态机、目标/站位/观察分离、世界实例绑定、旧 `poi_memory.json` 幂等迁移、任务终态事件索引和待同步 outbox。
- `mc_memory` 改为 `place_ref` 安全视图：模型不再接收精确坐标；精确坐标只在主人私聊由本地事实卡片补充。`mc_goto` 支持 `place_ref` 导航。
- 严格 A08-M：LivingMemory、嵌入、重排和旧文档检索只接收脱敏内容；QQ 私聊原文改为主题摘要，坐标、世界标识和私聊原文不进入记忆请求。
- MC 公共聊天改为只读状态受众：即使发起者是主人，也不能在公共聊天执行移动/挖掘/任务或读取私有记忆。
- 新增白名单群只读：群只能查询 `group_shared` / 本群 `group_only` 地点、群可见 LivingMemory 摘要和只读状态；不能写入、捕获群聊或控制游戏。主人可用 `mc_memory(share)` 把地点分享为 `shared` 或 `group:<群号>`。
- 任务终态由 worker 直接写结构化事件，短任务直返、通知丢失、取消、失败走同一幂等路径；旧 LivingMemory scope 保持不变。
- 测试基线更新为 370 项。

## 1.3.6

- 单任务 `mc_task_start` 会在 `short_task_wait_seconds`（默认 5 秒）内等待；完成、失败或取消时直接返回 inline 结果，并抑制重复的异步通知。
- 新增 `short_task_wait_seconds` 配置项，0 表示全部异步通知。
- 测试基线更新为 341 项。

## 1.3.5

- `goto` 在普通 Baritone 路线无路时，先尝试客户端短距离碰撞导航，帮助角色从床边等狭窄位置脱困，再进入开门/附近站位回退。
- 测试基线更新为 338 项。

## 1.3.4

- 任务成功完成后从恢复存储中删除对应检查点，避免已完成任务继续出现在可恢复列表。
- 测试基线更新为 335 项。

## 1.3.3

- Mod `0.7.1` 增加客户端侧导航破坏计数：导航期间观察玩家附近的实心方块变为空气，超过 `max_break` 就停止 Baritone 并恢复保护设置。
- 插件按任务剩余破坏预算下发 `max_break`；导航结束后把客户端确认的破坏数量计入任务预算，避免多次导航绕过总量限制。
- 客户端预算耗尽时，`goto` / 接近动作会明确报告“客户端侧破坏预算已用完”，不再静默继续或超时。
- 测试基线更新为 335 项。

## 1.3.2

- 普通 `goto` 失败后不再自动开启破坏；只有显式 `allow_break=true` 才执行受控掘进，避免普通移动静默升级为挖方块。
- 拾取和寻找工作台不再自动挖开挡路方块；`mc_pickup` 增加显式 `allow_break` 参数。
- 测试基线更新为 328 项。

## 1.3.1

- `goto` 主路径失败、开门和受控掘进都失败后，尝试目标附近的可站立位置；先探测目标所在竖直柱，再探测相邻柱，到达附近返回 `partial`，不再直接判定失败。
- `mc_goto` 目标不可站立时复用同一套附近站位搜索，不再只检查相邻一格。
- `mcstop` 快捷回复明确携带 `client_stop_confirmed=true`，停止确认不再只藏在任务状态字段里。
- 测试基线更新为 327 项。

## 1.3.0

- `simple` 工具面扩展为 25 个常用入口，补回挖掘、放置、拾取、容器、交互、进食、装备、攻击、扫描、设置重生点等基础动作。
- `mc_task_start` 的提示词和工具说明补充技能参数名，减少模型猜测 `target_pos` 等参数。
- 任务完成/失败通知增加 `task_id`，并支持 WebChat 私有会话；QQ 和 Minecraft 路由保持不变。
- 恢复前校验世界/维度；背包与检查点不一致时给出警告，不再盲目续作。
- `dig_down` / `mine_below` 逐层检查方块类型和保护区域。
- 建造保护改为按已放置位置登记，并记录维度；中途取消也能保护已完成部分。
- 测试基线更新为 324 项。

## 1.2.5

- 使用原始插件图标的完整造型重新制作 `logo.png`，保留全部黑色边缘和箭头细节，并增加适度留白。
- Release ZIP 与插件目录同步更新图标。

## 1.2.4

- 更换插件图标为双向箭头桥接图标（`logo.png`）。
- Release ZIP 与插件目录同步更新图标。

## 1.2.3

- 恢复检查点校验目标物品、资源和搬运方向；不匹配时重新执行，避免把中间产物进度当成目标进度。
- 测试基线更新为 318 项。

## 1.2.2

- 导航回退改为检查起点到终点的走廊是否与保护区域相交；相交时自动关闭破坏。
- 测试基线更新为 315 项。

## 1.2.1

- 修复 `farm(operation=both)` 检查点恢复时提前判定完成的问题；按已收割/已补种分别续作。
- 测试基线更新为 314 项。

## 1.2.0

- 任务恢复增加阶段检查点、库存基线、依赖分组和断点续作。
- 新增建筑/容器保护、可破坏类别限制和单次/单任务破坏预算。
- 新增 `mc_protect` 管理保护区域；建造和打开容器会自动登记。
- 默认 `simple` 工具面只暴露 11 个常用入口，减少模型上下文和轮询；`full` 保留全部调试工具。
- 采集、合成、烧炼、搬运、建造和农业支持阶段进度记录与恢复。
- 元数据版本更新为 1.2.0。

## 1.1.2

- 新增插件图标 `logo.png`，并随 Release ZIP 一起发布。
- 重写插件市场描述和 README，突出功能、安装和使用方式。
- 元数据版本更新为 1.1.2。

## 1.1.1

- 插件文件移到仓库根目录，AstrBot 可直接从 Git 安装并解析插件市场元数据。
- `metadata.yaml` 增加 `repo` 和 `tags`，版本更新为 1.1.1。
- Release ZIP 改为只打包根目录的插件运行时文件，不再包含 `mod/`、`tests/` 和文档。
- 同步 Mod `hello` 版本号为 0.7.0。

## 1.1.0

- 新增批量容器搬运：`mc_container_transfer(items=...)` 一次搬多种物品，只打开/关闭容器一次。
- `mc_move_item` 的 `count` 可一次搬多个；新增批量搬运上限和参数校验。
- 修复任务取消：`mc_task_cancel` / `mc_stop` 统一停止后台任务和客户端动作，并确认 `survival_busy`。
- 引入 `goal_outcome`：区分执行完成和目标达成；partial/unmet 不再冒充 fulfilled。
- 任务依赖要求前置目标 fulfilled；任务指标增加 goal 统计。
- 技能预算/资源接入 TaskSpec；执行期间使用预算超时和租约续期。
- 新增高优先级抢占：低优先级可抢占任务会先停止并确认客户端空闲。
- 普通 goto 无路时先尝试开门，仍无路才回退一次受控掘进。
- 复合指令解析出未处理分句时，整句交给 Agent，不再静默丢步骤。
- 任务 ID 加入实例前缀，避免热重载后与恢复快照 ID 冲突。
- 恢复使用 remaining_seconds 收缩预算，并明确标记为 `rerun`。

## 0.7.0 (Mod)

- `scan` 新增 `doors` 数组，供插件优先尝试开门。
- `place_at` / `placementSite` 排除玩家自身碰撞箱，修复脚下放置超时。
- `beginCraft` 对 3×3 配方优先返回 `CRAFT_REQUIRES_TABLE`。
- 保留协议 3；与插件 1.1.x 配套。

## 0.6.0

- 首个公开整理版本的基础：L0 原语、L1/L2 技能、Baritone 安全寻路、真实库存验收、任务调度器。
- 协议 3；与插件 1.0.x 配套。
