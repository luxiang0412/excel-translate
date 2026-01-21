# Excel Translate

使用大模型翻译 Excel 文件，同时保留所有格式、样式、公式、合并单元格、列宽、行高等。

## 功能特性

- 支持 `.xlsx` 和 `.xls` 格式
- 保留所有单元格格式（字体、颜色、边框、填充等）
- 保留公式（不翻译公式内容）
- 保留合并单元格
- 保留列宽、行高
- 支持多 Sheet 翻译
- 支持 OpenAI 兼容 API
- 批量翻译优化，减少 API 调用
- 进度条显示

## 安装

```bash
# 使用 uv
uv sync

# 或使用 pip
pip install -e .
```

## 使用方法

### 基本用法

```bash
excel-translate translate input.xlsx -o output.xlsx --api-key your-api-key
```

### 完整参数

```bash
excel-translate translate input.xlsx \
    -o output.xlsx \
    --target-lang en \
    --source-lang zh \
    --api-key your-api-key \
    --base-url https://api.openai.com/v1 \
    --model gpt-4o-mini \
    --batch-size 20 \
    --sheets "Sheet1,Sheet2"
```

### 使用环境变量

```bash
export OPENAI_API_KEY=your-api-key
export OPENAI_BASE_URL=https://api.openai.com/v1

excel-translate translate input.xlsx -o output.xlsx --target-lang en
```

### 查看文件信息

```bash
excel-translate info input.xlsx
```

## 参数说明

| 参数 | 短选项 | 必填 | 默认值 | 说明 |
|------|--------|------|--------|------|
| input | - | 是 | - | 输入 Excel 文件路径 |
| --output | -o | 否 | {input}_translated.xlsx | 输出文件路径 |
| --target-lang | -t | 否 | zh | 目标语言 |
| --source-lang | -s | 否 | auto | 源语言（auto 自动检测） |
| --api-key | -k | 否 | 环境变量 OPENAI_API_KEY | API 密钥 |
| --base-url | -u | 否 | 环境变量 OPENAI_BASE_URL | API 基础 URL |
| --model | -m | 否 | gpt-4o-mini | 模型名称 |
| --batch-size | -b | 否 | 20 | 每批翻译的单元格数量 |
| --sheets | - | 否 | 全部 | 指定要翻译的 Sheet 名称（逗号分隔） |

## 翻译规则

以下内容会被跳过，不进行翻译：

- 空单元格
- 公式单元格（以 `=` 开头）
- 纯数字单元格
- 合并单元格的非首单元格

## 依赖

- Python >= 3.13
- openpyxl - 处理 .xlsx 文件
- xlrd/xlwt/xlutils - 处理 .xls 文件
- openai - OpenAI 兼容 API 客户端
- typer - CLI 框架
- rich - 终端美化输出

## License

MIT
