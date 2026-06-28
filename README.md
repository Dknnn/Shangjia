# 淘宝半自动上架助手

帮商家把 Excel 商品表 + 主图，自动生成**千牛手动上架材料包**（标题、卖点、详情、整理好的主图路径）。

> 不调用淘宝 API，无需开放平台资质。最后在卖家中心人工点发布即可。

## 功能

- 从 Excel/CSV 批量导入货号、价格、类目、主图
- AI 生成标题、5 条卖点、详情描述（OpenAI 兼容接口）
- 导出 `千牛上架清单.xlsx` + 每个 SKU 独立文件夹
- 支持命令行和简易 Web 界面

## 安装

```bash
cd f:\XnCode\zidongshangjia
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

编辑 `.env`，填入 AI 接口密钥（百炼、DeepSeek、OpenAI 等兼容接口均可）。

## 使用

### 最快方式（Windows）

双击 **`运行.bat`**，按菜单选择：

| 选项 | 说明 |
|------|------|
| 1 | 打开网页上传 Excel |
| 2 | 用模板测试生成（不调 AI） |
| 3 | 选自己的 Excel 正式生成 |
| 4 | 生成/打开导入模板 |

也可双击 **`启动网页.bat`** 直接进入网页界面。

### 1. 生成导入模板

```bash
python main.py template
```

模板在 `templates/商品导入模板.xlsx`。

### 2. 填写 Excel

| 列 | 说明 |
|----|------|
| 货号 | 必填，作商家编码 |
| 售价 / 成本价 | 至少填一个 |
| 主图文件夹 | 相对 Excel 的路径，如 `images/SKU001` |
| 类目、品牌、材质、关键词、备注 | 给 AI 参考 |

### 3. 生成上架包

```bash
python main.py run templates/商品导入模板.xlsx
```

或测试模式（不调 AI）：

```bash
python main.py run your.xlsx --dry-run
```

### 4. Web 界面（可选）

```bash
python webui.py
```

浏览器打开 http://127.0.0.1:5050

## 输出结构

```
data/output/上架包_20260628_123456/
├── 千牛上架清单.xlsx      # 汇总表，按行去千牛发布
├── 使用说明.txt
├── SKU001/
│   ├── 上架说明.txt       # 可复制粘贴的文案
│   └── 主图/
│       ├── SKU001_01.jpg
│       └── SKU001_02.jpg
└── SKU002/
    └── ...
```

## 千牛发布步骤

1. 登录 [千牛卖家中心](https://myseller.taobao.com) → 发布商品
2. 打开 `千牛上架清单.xlsx` 对应行
3. 复制标题、详情；上传主图文件夹里的图片
4. 手动选择类目、运费模板
5. 保存或上架

## 测试

```bash
pytest tests/ -v
```

## 配置项（.env）

| 变量 | 说明 |
|------|------|
| AI_API_BASE | 兼容接口地址 |
| AI_API_KEY | API Key |
| AI_MODEL | 模型名 |
| TITLE_MAX_CHARS | 标题最大字数，默认 30 |
| DEFAULT_MARKUP | 仅填成本时的加价倍率，默认 2.0 |

## 免责声明

本工具仅供合法店铺运营使用。生成文案需人工复核，遵守淘宝平台规则。
