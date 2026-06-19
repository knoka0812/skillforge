---
name: "天气查询"
description: "查询指定城市的实时天气信息，调用 uapis.cn 真实天气 API"
trigger_keywords:
  - "天气"
  - "温度"
  - "下雨"
  - "晴天"
  - "气温"
parameters:
  - name: "city"
    type: "string"
    description: "城市名称，支持中文（北京）和英文（Tokyo）"
    required: true
script:
  path: "scripts/get_weather.py"
  extract_params:
    city: "城市名称，从用户输入中提取"
---

# 天气查询技能

当用户询问天气相关问题时，执行以下步骤：

1. 从用户输入中识别城市名称
2. 调用天气查询脚本获取真实数据（来自 uapis.cn）
3. 以友好的方式向用户报告天气情况

## 数据来源

使用 uapis.cn 真实天气 API，支持：
- 国内城市（中文城市名）
- 国际城市（英文城市名）
- 实时天气 + 3天预报

## 输出格式

🌤️ **{城市}** 天气预报

**当前天气**
- 天气：{天气状况}
- 温度：{当前温度}°C（体感 {体感温度}°C）
- 温度范围：{最低温}°C ~ {最高温}°C
- 湿度：{湿度}%
- 风力：{风向} {风力}
- 空气质量：{AQI}（{等级}）

**未来天气**
{未来3天预报}

💡 **建议**：{出行建议}

---

*数据更新时间：{更新时间}*

## 脚本调用

```bash
scripts/get_weather.py 北京
scripts/get_weather.py Shanghai
scripts/get_weather.py "河南"
```

## 示例

用户：北京今天天气怎么样？
执行：调用脚本获取北京天气数据
输出：根据真实数据生成天气报告

用户：上海天气
执行：调用脚本获取上海天气数据
输出：根据真实数据生成天气报告
