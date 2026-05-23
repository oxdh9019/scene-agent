# Scene Agent

基于 Tick 的角色模拟引擎，通过多智能体协作生成故事。

## 快速开始

```bash
python main.py "深夜拉面馆，一个疲惫的黑客在等一碗面"
python main.py --scene "场景" --ticks 15 --model MiniMax-M2.7
```

## 核心参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `scene` | 场景描述（一句话） | 必须 |
| `--ticks` | 最大 tick 数 | 20 |
| `--model` | 模型名称 | MiniMax-M2.7 |

## 架构

### 四阶段流程

```
用户输入 → Scene Init → Character State → Simulation Loop → Output
```

1. **Scene Init** — 将用户的一句话扩展为完整场景 + 角色定义（调用 MiniMax API）
2. **Character State** — 从角色定义创建运行时状态（持久化 diary、reflections）
3. **Simulation Loop** — 每个 tick：perceiver 构建感知 → decision_maker 决定动作 → 写日记 → 生成叙事 → 条件触发反思
4. **Output** — 保存 JSON + Markdown 到 `~/.hermes/projects/scene-agent/output/`

### Tick 内数据流

```
perceiver.build_perception()     → 构建当前角色看到的场景
decision_maker.decide_action()    → MiniMax API → {action, dialogue, new_state, new_goal}
memory.manager.write_diary()      → 追加日记
memory.manager.reflect()         → 条件反思（每2 ticks，drama ≥ 0.2）
narrative.generate_narrative()   → 生成第三人称叙事段落
```

### 结束逻辑

| 触发条件 | 处理方式 |
|----------|----------|
| 角色动作含离开关键词 | `_add_departure_reactions()` 为其他角色添加反应 |
| 检测到离开意向（起身、该走了） | `_add_graceful_ending()` 优雅收尾 |
| 达到 max_ticks | `_add_graceful_ending(skip_acteds=True)` |

## 角色数据结构

```python
Character:
  name, personality, inner_conflict, current_state, goal
  secret, relationship
  age, education, gender, growth_environment
  speaking_style, behavioral_signature
  emotional_triggers, decision_bias, subconscious
  temperature  # LLM temperature，影响决策随机性
```

## API 密钥

从 `~/.hermes/auth.json` 读取 `credential_pool.minimax-cn[0].access_token`，或设置环境变量 `MINIMAX_CN_API_KEY`。

## 项目结构

```
scene_agent/
├── scene_init/
│   └── init.py           # 场景扩展
├── character/
│   └── manager.py        # 角色状态管理
├── memory/
│   └── manager.py        # 日记 & 反思
├── simulation/
│   ├── loop.py          # 模拟循环
│   ├── perceiver.py     # 感知构建
│   ├── decision_maker.py # 决策
│   ├── narrative.py     # 叙事生成
│   └── end_judge.py     # 结束判断
└── schema.py            # 数据模型
```

## License

MIT