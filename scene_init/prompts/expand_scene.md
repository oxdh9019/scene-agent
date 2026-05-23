# 场景展开

## 任务

用户输入：{user_input}

请严格按照以下JSON格式输出，**不要任何解释**，只输出两个JSON代码块。

### JSON块1：场景

```json
{{"name":"场景名称（15字以内）","description":"场景描述（40字以内）","rules":["规则1","规则2"],"props":["道具1","道具2"]}}
```

### JSON块2：2个角色

```json
{{"characters":[{{"name":"角色姓名","personality":"性格关键词（15字）","age":数字,"education":"学历背景","gender":"性别","growth_environment":"家庭成长环境","speaking_style":"语言风格（10字）","behavioral_signature":"典型行为模式（15字）","emotional_triggers":["情绪触发词1","情绪触发词2"],"decision_bias":"决策倾向（10字）","subconscious":["潜意识规则1","潜意识规则2"],"inner_conflict":"内在矛盾（20字）","current_state":"当前状态（20字）","goal":"目标（20字）","relationship":"与角色2的关系"}}]}}
```

### 要求

- 角色之间要有潜在冲突或张力
- **relationship要体现具体历史背景**，如"曾经的师徒"、"前任搭档"、"债务人与债权人"等，并能从对话中流露出来
- **内在矛盾必须通过动作或神态暗示**，避免直接陈述。例如："想退出江湖"可表现为"手无意识摸向口袋里的旧物，又缩回"；"职责与人性冲突"可表现为"按住手铐的动作慢了半拍"
- **behavioral_signature要包含一个可被观察的细微动作**，用于在叙事中展现内心状态
- emotional_triggers 和 subconscious 至少各1条
- subconscious 是自动触发的潜意识规则
- 场景描述应包含至少一个感官元素（声音、光线、气味），为叙事提供氛围锚点
