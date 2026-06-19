---
name: "翻译助手"
description: "中英文互译，支持句子和段落翻译"
trigger_keywords:
  - "翻译"
  - "translate"
  - "英文"
  - "中文"
  - "怎么说"
parameters:
  - name: "text"
    type: "string"
    description: "需要翻译的文本"
    required: true
  - name: "direction"
    type: "string"
    description: "翻译方向：zh2en 或 en2zh"
    required: false
---

# 翻译助手技能

当用户需要翻译时，执行以下步骤：

1. 识别源语言和目标语言
2. 进行翻译
3. 提供翻译结果，必要时提供音标或解释

## 翻译规则

- 中文→英文：使用地道英语表达
- 英文→中文：使用自然流畅的中文
- 保留专有名词原样
- 提供示例用法（可选）

## 示例

用户：把"人工智能正在改变世界"翻译成英文
输出：Artificial intelligence is changing the world.

用户：How do you say "machine learning" in Chinese?
输出：机器学习
