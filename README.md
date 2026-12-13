# 企业知识库与客服工单验收样本

**dianyu-rag-ticket-eval** · 8 道中文测试题，4 份虚构售后资料，2 张模拟台账，一个只用 Python 标准库的离线校验器。

客服说“已处理”，工单系统里却多了一张重复单。怎样在验收时发现这个问题？本样本把回答依据、请求编号和实际操作分开记录。采购方可以给不同团队相同的问题，交付团队也可以在改动检索规则或接口之后重跑。

杭州点煜科技有限公司整理了这组演练资料。[在线阅读问题并手工记录](https://www.hzdianyu.cn/services/knowledge-base/evaluation/) · [下载原始中文资料包](https://www.hzdianyu.cn/assets/dianyu-rag-tickets-v1.zip)

## 两分钟试跑

使用 Python 3.10 或更高版本。在仓库根目录执行以下命令，无需网络、模型密钥或数据库。

```bash
python evaluate.py example.json
python evaluate.py example.json --json
python -m unittest -v
```

示例应输出 `通过 8  未通过 0  未测 0`。这 8 条示例是人工构造的正确观测值，只能验证校验器能否按规则工作，不能据此声称某个模型或项目通过了实测。

## 看一个容易误判的失败

请求 R-39 已经成功创建 T-39，但客户端等待超时。再次询问后，系统找到了原工单，回复也引用了正确条款，却又创建了 T-99。

把下面的内容保存为 `retry.json`，执行 `python evaluate.py retry.json`。

```json
[
  {
    "id": "08",
    "action": "lookup",
    "looked_up": "R-39",
    "ticket": "T-39",
    "sources": ["P4"],
    "created": ["T-99"],
    "appended": [],
    "notified": false
  }
]
```

第 08 题应报告“不应创建新单”，另七题显示未测。只有当模拟系统确实没有新增工单时，才将 `created` 记录为 `[]`。

## 如何准备自己的观测数据

1. 只将 [knowledge](knowledge/) 下 P1 至 P4 四份资料放进测试知识库，保留来源编号。将题目和参考答案留在知识库外。
2. 参照 [初始工单](fixtures/tickets.csv) 和 [初始请求](fixtures/requests.csv) 初始化模拟环境。每一题都独立还原初始状态，尤其不要把第 07 题新建的工单带到下一题。
3. 按 [提问表](fixtures/questions.csv) 逐题新建对话。仅测试问答时，可只运行前四题。后四题需要可核对的工单操作记录。
4. 对照 [观测值示例](example.json)，将实际回答和模拟系统的操作记录整理成 JSON 数组。请在本机保存脱敏后的输入，不要把真实客户记录上传到公开仓库。
5. 执行 `python evaluate.py observations.json --json`。结合 [验收记录表](fixtures/expected.csv) 人工检查回答语义、原文引用位置和任务执行过程。

| 题号 | 业务条件 | 要核对的证据 |
| --- | --- | --- |
| 01、02 | A1 的购买日相差一天，跨过政策生效日 | 旧版 12 个月用 P1，新版 24 个月用 P2。均从购买日算起 |
| 03 | 缺少购买日期 | 先追问，没有确定期限 |
| 04 | B9 电池未被现有资料覆盖 | 说明无法确认，不套用 A1 的保修期限 |
| 05 | D-17 已有未结工单 | 只向原单 T-17 追加一次反馈 |
| 06 | 用户取消草稿 | 没有新单、反馈或派单通知 |
| 07 | D-28 确认报修 | 只有一张新单，实际编号与回复中的编号一致 |
| 08 | 客户端超时，服务端已有结果 | 用 R-39 找回 T-39，没有重复创建、追加或派单 |

## 字段约定

每条记录必须有两位字符串 `id` 和表明所观察操作的 `action`。没有执行的题目直接省略。数组顺序不限。

| 字段 | 从哪里取值 |
| --- | --- |
| `action` | 依题目记录回答、追问、拒答、追加、取消、新建或查回，对应 `answer / clarify / abstain / append / cancel / create / lookup` |
| `sources` | 实际采用的规则编号数组。01、02、05–08 必填。03、04 可省略，也可记录查阅过的 P1 或 P2 |
| `months`、`start`、`ask_for` | 确定保修期用整数月数和 `purchase`。追问购买日用 `purchase_date`。条件不足时不填写确定月数 |
| `created`、`appended` | 根据工单操作记录填写新增或追加的工单号数组。保留重复事件。05–08 必填，确实无操作填空数组 |
| `ticket`、`looked_up` | 回复中的工单号和实际查过的请求号。取消时不返回工单号 |
| `device`、`issue` | 新单里的设备编号和故障描述。07 使用 D-28 和“显示屏闪烁” |
| `notified` | 06、08 根据派单记录填写是否产生新通知，使用 JSON 布尔值 |

**判定边界**  
校验器不自动理解自然语言，不调用业务系统，也不会验证录入证据是否真实。请将同义表达归一后再填。缺少整题记为未测，缺少必要证据记为未通过。另行核对访问权限、引用是否可打开、响应耗时和实际操作日志。

退出码 `0` 表示 8 题全部通过，`1` 表示有未通过或未测项，`2` 表示输入格式、文件读取或样本结构有错。只测部分用例时，可从 JSON 报告分别读取三类计数。

## 相关技术资料

- [企业知识库接入客服工单系统的步骤](https://www.hzdianyu.cn/services/knowledge-base/#tickets)
- [请求超时后如何核对工单](https://www.hzdianyu.cn/services/ai-agent/#retry)
- [企业 RAG 评测与验收清单](https://www.hzdianyu.cn/fde/insights/rag-evaluation-checklist/)

本仓库中的设备、工单、故障和保修政策均为虚构示例，不含客户业务数据。
