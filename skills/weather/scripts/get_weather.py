#!/usr/bin/env python3
"""
天气查询脚本
调用 uapis.cn 真实天气 API
"""

import json
import sys

try:
    from uapi import UapiClient
    from uapi.errors import UapiError
except ImportError:
    print(json.dumps({"error": "请先安装 uapi-sdk-python: pip install uapi-sdk-python"}, ensure_ascii=False))
    sys.exit(1)


def get_weather(city: str, extended: bool = True, forecast: bool = True) -> dict:
    """
    获取天气信息
    
    Args:
        city: 城市名称（支持中文如"北京"，英文如"Tokyo"）
        extended: 是否返回扩展气象字段
        forecast: 是否返回多天预报
    
    Returns:
        天气数据字典
    """
    client = UapiClient("https://uapis.cn")
    
    try:
        result = client.misc.get_misc_weather(
            city=city,
            adcode="",
            extended=extended,
            forecast=forecast,
            hourly=False,
            minutely=False,
            indices=True,
            lang="zh"
        )
        return result
    except UapiError as exc:
        return {"error": f"API错误: {exc}"}


def format_output(data: dict) -> dict:
    """格式化输出数据，提取关键字段"""
    if "error" in data:
        return data
    
    # 基础信息
    output = {
        "city": data.get("city", ""),
        "province": data.get("province", ""),
        "district": data.get("district", ""),
        "weather": data.get("weather", ""),
        "weather_icon": data.get("weather_icon", ""),
        "temperature": data.get("temperature"),
        "humidity": data.get("humidity"),
        "wind_direction": data.get("wind_direction", ""),
        "wind_power": data.get("wind_power", ""),
        "report_time": data.get("report_time", ""),
    }
    
    # 扩展信息
    if data.get("feels_like") is not None:
        output["feels_like"] = data["feels_like"]
    if data.get("visibility") is not None:
        output["visibility"] = data["visibility"]
    if data.get("aqi") is not None:
        output["aqi"] = data["aqi"]
        output["aqi_category"] = data.get("aqi_category", "")
    
    # 温度范围
    if data.get("temp_max") is not None:
        output["temp_max"] = data["temp_max"]
    if data.get("temp_min") is not None:
        output["temp_min"] = data["temp_min"]
    
    # 生活建议
    life_indices = data.get("life_indices", {})
    if life_indices:
        output["suggestion"] = ""
        # 优先使用出行建议
        if "travel" in life_indices:
            output["suggestion"] = life_indices["travel"].get("advice", "")
        # 或使用穿衣建议
        elif "clothing" in life_indices:
            output["suggestion"] = life_indices["clothing"].get("advice", "")
    
    # 预报数据（简化）
    forecast_data = data.get("forecast", [])
    if forecast_data:
        output["forecast"] = [
            {
                "date": f.get("date", ""),
                "weather_day": f.get("weather_day", ""),
                "weather_night": f.get("weather_night", ""),
                "temp_max": f.get("temp_max"),
                "temp_min": f.get("temp_min"),
            }
            for f in forecast_data[:3]  # 只取前3天
        ]
    
    return output


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print(json.dumps({"error": "请提供城市名称，如: python get_weather.py 北京"}, ensure_ascii=False))
        sys.exit(1)
    
    city = sys.argv[1]
    
    try:
        data = get_weather(city, extended=True, forecast=True)
        output = format_output(data)
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except Exception as e:
        print(json.dumps({"error": f"查询失败: {str(e)}"}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
