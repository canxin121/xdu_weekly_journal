# 周记批量生成工具

## 概览
- 基于单一模板 `周记模板.tex.template` 和一份 JSON 数据，批量生成任意数量的周记 TEX/PDF。
- 顶层共用字段一次配置（学院、专业、题目、姓名、学号、导师、电子签名），每周只填写工作/问题/计划/意见。
- 导师意见栏自动追加电子签名。

## 环境要求
- Python 3.7+（仅使用标准库）
- LaTeX：`pdflatex` 可用（推荐 TeX Live）
- 中文支持：模板使用 `CJKutf8`，TeX Live 默认中文字体即可满足。

## 数据格式
```json
{
  "common": {
    "college": "电子工程",
    "major": "专业名称",
    "title": "课题名称",
    "student": "张三",
    "id": "2024000000",
    "advisor": "李四",
    "signature": "sign.jpg"  // 可选；绝对路径或相对 JSON 所在目录，缺省则保留签名栏供手写
  },
  "weeks": [
    {
      "week": 1,
      "work": "本周主要完成了……",
      "issue": "遇到的问题是……",
      "plan": "下周计划……",
      "opinion": "导师意见示例……"
    }
    // 继续添加周记录
  ]
}
```

## 使用
生成 TEX+PDF：
```bash
python generate_weekly_logs.py --data weekly_data.json --output-dir generated_logs --compile
```
仅生成 TEX 不编译：
```bash
python generate_weekly_logs.py --data weekly_data.json --output-dir generated_logs
```
- 输出文件按周号命名：`week01.tex/pdf`, `week02.tex/pdf`, ...
- 签名图片会从 `common.signature` 指定路径复制到输出目录后被引用；缺失时会给出警告。