# 学习档案约定

首次建档或适配已有仓库时读取。优先现有结构，短主题可把问答合在笔记里；不要求每次创建所有文件。

```text
学习项目/
├── .learning-journal.json
├── README.md
├── PROGRESS.md
├── notes/<主题>.md
├── qa/<主题>.md
└── learning-inbox/<会话ID>.md
```

没有现成项目则放到当前工作目录的 `learning/`。侧聊收件仅需要时创建。

## 配置与覆盖范围

以下字段是示意，首次写入替换成实际值，没有 ID 用 null。路径相对项目根；不为填字段读取无关会话。

```json
{
  "version": 1,
  "topic": "学习主题",
  "paths": {
    "index": "README.md",
    "progress": "PROGRESS.md",
    "notes": "notes",
    "qa": "qa",
    "inbox": "learning-inbox"
  },
  "primary": {"threadId": null, "hostId": null},
  "sources": [
    {
      "threadId": null,
      "hostId": null,
      "title": "工具返回的标题",
      "relation": "primary",
      "purpose": "outline-learning",
      "linkedConceptIds": [],
      "relationBasis": "明确父侧聊引用或用户指定",
      "coverage": "partial",
      "processedTurnIds": [],
      "processedMessageIds": [],
      "olderTurnsCursor": null,
      "pendingItemCursors": [],
      "lastCheckedAt": null,
      "pendingReason": null
    }
  ]
}
```

relation 可为 primary、side、user-selected；coverage 可为 partial、complete-through-check、unavailable。完整只指检查时可访问的范围，不含未来消息。

purpose 用于区分 outline-learning（主线）、concept-qa（知识答疑）。事务侧聊默认不登记为学习来源；用户明确排除的会话可只保存 ID 和排除理由，不保存其正文。linkedConceptIds 将答疑关联回主线概念。无法确认用途时保留候选状态，不先读入全部内容再混入笔记。

消息在笔记、问答、进度全部归并后才标为已处理；有未读 item 页就保存游标。重复读取必须幂等。恢复时检查最近回合，避免按 turn ID 跳过同一回合后来新增的消息。没有 ID/游标时用日期、标题及明确已读范围替代，不伪造。

## 笔记、问答与进度

笔记包含：日期与概念 ID、理解和证据状态、问题与直觉、原理和推导/数据流、适用条件、混淆点、来源和版本；确有修订才附旧理解和修正原因。

问答条目：

```text
Q-稳定编号：学习者的问题
背景/困惑：为什么问，前置理解是什么。
回答：关键解释与推导；长内容链接到笔记。
追问/纠错：新条件或修正。
状态：待回答 / 已解释待验证 / 学习者已复述 / 待复习。
来源：会话、回合/消息、资料或源码版本。
```

保留原意；教师自行提出的问题标为复习题，不冒充用户曾问。重复问题补来源，新困惑不能被去重吞掉。

进度按主题记：讲到哪里、学习者展示过什么理解、源码和实验分别做了什么、卡点和下一步。避免虚构掌握百分比。

主线进度和知识点理解状态分别维护。例如主线仍在“AR 与 Flow 的单步执行”，侧聊深入了 attention，也只能更新对应答疑及其理解证据；不能把主线的 batching 课程标为完成。

## 侧聊收件

每条包含来源会话/消息、日期、主题、知识增量、真实问答、纠错和未解问题。侧聊只改自己的收件文件。主会话归并后标注条目已处理，保留来源，不仅删除文件。
