# legal-writing-samples

**检查一份空心草稿**　把“原告 被告 诉讼请求 事实与理由 证据 此致 具状人 【待补充：诉讼请求】”粘贴到校验页。页面提示定位空项，暂停显示百分比。对自带文件运行 check --file 时，占位符、纯标题或未识别到完整落款日期会触发复核提醒并返回 1。内置教学范文有意遮盖日期，check --sample 保留提醒，退出码只按结构覆盖计算。日期识别是全文启发式匹配，不能证明落款有效。API 的 complete 保留关键词覆盖语义，结合 draft_warnings 和 needs_review 看待复核项。未登记条号需自行查证效力。

**标题齐了，事实可能还没填。** [试用文书装配台](https://liujunchao-nju.github.io/legal-writing-samples/)，点击缺项回到输入框。切换文种时草稿互相独立。用虚构内容试填民事起诉状，下载 complaint.json，在主分支源码目录执行下方命令。

    python -m lws draft --type complaint --vars complaint.json --strict --format docx --out draft.docx

严格模式要求填写受文主体、署名和各必填项。受文主体和署名只填一次，系统按文种放入对应段落。旧版 JSON 如果另填了具体的法院或签名段落，以该段落为准。请清除可选项里未替换的模板占位符。检查失败会在写文件前退出，适合批量装配前自检。关键词覆盖率和填项检查都无法判断事实或法律结论是否正确。


[![tests](https://github.com/liujunchao-nju/legal-writing-samples/actions/workflows/tests.yml/badge.svg)](https://github.com/liujunchao-nju/legal-writing-samples/actions/workflows/tests.yml)
[![PyPI version](https://img.shields.io/pypi/v/legal-writing-samples.svg)](https://pypi.org/project/legal-writing-samples/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-在线文书装配与校验台-1e40af.svg)](https://liujunchao-nju.github.io/legal-writing-samples/)

中文法律文书范文库：十五类常见文书的要素模型与写作大纲，十五篇基于公开案例（或脱敏示例）改写的范文（逐篇标注参照案号或来源），一个把条号引用纳入自动校验的检查工具，以及立场维度与离线 HTML 产物。同时提供可直接克隆安装的 Agent Skill 形态，降低使用门槛。

> 免安装在线体验：[中文法律文书在线装配、范文库与条号校验台（GitHub Pages，零数据上传）](https://liujunchao-nju.github.io/legal-writing-samples/)

## 为什么做这个

学写法律文书，通常有两条路：看教材上的结构说明，或者读法院公开的裁判文书。前者抽象，后者是结果而非过程，中间那一步「一份合格的文书究竟长什么样、为什么这么写」反而最难找。

这个仓库做三件事。

第一，把每类文书的**要素**拆出来。起诉状该写哪几项、答辩状该先说什么、再审申请书为什么必须落到法定事由，都写成可加载的清单。配套一个校验命令，把写好的文书过一遍，缺什么一目了然。

第二，范文都基于**公开案例**改写，并在文首标注参照的案号与来源。不是凭空编的例子，而是真实纠纷里的文书形态。两篇范文参照同一案件的对向立场（同一买卖合同纠纷的起诉状与答辩状），另两篇参照同一案件的两个阶段（劳动仲裁申请书与上诉状），方便对照攻防与程序的推进。

第三，文书的法条引用**可校验**。范文正文里出现的条号，会被拿去与经核验的法条库比对，出现未登记或已过时的条号，测试会直接失败。

## 安装

```bash
pip install legal-writing-samples
```

从源码开发安装：`pip install -e .`（零运行时第三方依赖；开发期编辑 YAML 可选 `pip install -e ".[yaml]"`）。Python 3.9 及以上（CI 覆盖 3.10–3.13）。

## 用法

```bash
# 列出文书类型与范文
lws list

# 查看某类文书的定义与依据
lws show --type complaint

# 查看某篇范文全文（含参照案号）
lws show --sample 05

# 生成写作大纲（结构可填的骨架）
lws outline --type appeal --out 上诉状大纲.md

# 立场维度：按原告/被告等立场翻转提示
lws outline --type complaint --party 原告
lws check  --type complaint --party 被告 --file 答辩状.md

# 离线 HTML 产物：单文件、内联样式、无任何外部引用
lws outline --type counterclaim --party 反诉人 --format html --out 大纲.html
lws check  --type complaint --file 草稿.md --format html --out 校验报告.html

# 校验一份文书的要素与正文法条引用是否齐备（支持 .md / .txt / .docx）
lws check --type complaint --file 我的起诉状.docx
lws check --sample 01          # 也可以校验范文自身
lws check --type complaint --file 我的起诉状.md --markdown --out 校验报告.md

# 结构化文书装配（导出变量模板 -> 填充生成 Markdown 或标准 A4 法院排版 .docx）
lws draft --type complaint --schema --out complaint_vars.json
lws draft --type complaint --vars complaint_vars.json --format docx --out 民事起诉状.docx

# 启动零依赖 MCP Server（供 Claude Desktop / Cursor / Codex 直接调用）
lws mcp

# 查看法条库，或某一条的原文
lws laws
lws laws --key 民事诉讼法第172条

# 校验全部数据文件的结构与条号引用
lws verify
```

`check` 只做提醒不判分：关键词没命中的要素，可能只是换了表述。它的用处是把「整类要素漏写」挡在交付之前。

Python API：

```python
from lws import check_document, list_samples, load_laws, render_outline

print(render_outline("retrial"))                       # 写作大纲
result = check_document("complaint", open("起诉状.md", encoding="utf-8").read())
print(result["missing_required"])                      # 缺失的必备要素
print(load_laws()["民事诉讼法第172条"]["text"])         # 取回条文原文
print([s["reference"]["case_id"] for s in list_samples()])
```

### MCP Server 接入（Claude Desktop / Cursor / Windsurf / Codex）

```json
{
  "mcpServers": {
    "legal-writing-samples": {
      "command": "lws",
      "args": ["mcp"]
    }
  }
}
```

## 支持的文书类型

| 类型标识 | 名称 | 分类 | 主要依据 |
| --- | --- | --- | --- |
| `complaint` | 民事起诉状 | 民事诉讼文书 | 民事诉讼法第 122 条、第 124 条 |
| `defense` | 民事答辩状 | 民事诉讼文书 | 民事诉讼法第 128 条 |
| `arbitration` | 劳动争议仲裁申请书 | 劳动争议文书 | 劳动争议调解仲裁法第 2 条、第 5 条、第 27 条 |
| `appeal` | 民事上诉状 | 民事诉讼文书 | 民事诉讼法第 171 条、第 172 条 |
| `retrial` | 民事再审申请书 | 民事诉讼文书 | 民事诉讼法第 210 条、第 214 条、第 216 条 |
| `defense-speech` | 刑事辩护词 | 刑事诉讼文书 | 刑事诉讼法第 37 条、刑法第 27 条、第 67 条 |
| `counterclaim` | 民事反诉状 | 民事诉讼文书 | 民事诉讼法第 143 条、民诉法解释第 232 条 |
| `preservation` | 诉讼财产保全申请书 | 民事诉讼文书 | 民事诉讼法第 103 条、第 105 条、第 108 条 |
| `evidence-investigation` | 调查收集证据申请书 | 民事诉讼文书 | 民事诉讼法第 67 条、第 64 条 |
| `jurisdiction-objection` | 管辖权异议申请书 | 民事诉讼文书 | 民事诉讼法第 130 条 |
| `withdrawal` | 撤诉申请书 | 民事诉讼文书 | 民事诉讼法第 148 条、民诉法解释第 238 条 |
| `payment-order` | 支付令申请书 | 民事诉讼文书 | 民事诉讼法第 225 条、民诉法解释第 427 条、第 429 条、劳动争议调解仲裁法第 16 条 |
| `enforcement` | 强制执行申请书 | 民事诉讼文书 | 民事诉讼法第 247 条、第 250 条、第 259 条 |
| `legal-opinion` | 法律意见书 | 非诉法律文书 | 律师法第 28 条、第 31 条 |
| `lawyer-letter` | 律师函 | 非诉法律文书 | 律师法第 28 条、第 31 条 |

新增一类文书不需要改代码，在 `lws/data/documents/` 下加一个 YAML 文件即可。

## 范文与参照来源

| 范文 | 文书类型 | 参照案例 | 来源 |
| --- | --- | --- | --- |
| 01 民事起诉状（买卖合同货款纠纷） | complaint | 某科技有限公司诉某风能公司买卖合同纠纷案 | 人民法院案例库参考案例 2023-01-2-084-001 |
| 02 民事答辩状（买卖合同货款纠纷） | defense | 同上（对向立场） | 人民法院案例库参考案例 2023-01-2-084-001 |
| 03 劳动仲裁申请书（网络主播劳动关系确认） | arbitration | 李某诉某文化传播公司劳动争议案 | 人民法院案例库参考案例 2023-07-2-490-001 |
| 04 民事上诉状（劳动关系确认纠纷） | appeal | 同上（二审阶段） | 人民法院案例库参考案例 2023-07-2-490-001 |
| 05 民事再审申请书（商品房预售合同履行） | retrial | 上海某公司诉青岛某房地产公司房屋买卖合同纠纷案 | 人民法院案例库参考案例 2023-01-2-091-001 |
| 06 刑事辩护词（非法捕捞水产品罪，从犯） | defense-speech | 黄某辉、陈某等 8 人非法捕捞水产品刑事附带民事公益诉讼案 | 最高人民法院指导性案例 213 号 |
| 07 民事反诉状（买卖合同质量异议反诉） | counterclaim | 甲设备公司诉乙工程公司买卖合同纠纷反诉案（示例脱敏） | 示例范文（脱敏，仅供格式参考） |
| 08 诉讼财产保全申请书（民间借贷诉中保全） | preservation | 徐某诉陈某民间借贷纠纷财产保全案（示例脱敏） | 示例范文（脱敏，仅供格式参考） |
| 09 强制执行申请书（货款债权执行） | enforcement | 某贸易公司申请执行某制造公司买卖合同纠纷案（示例脱敏） | 示例范文（脱敏，仅供格式参考） |
| 10 管辖权异议申请书（借款纠纷管辖连接点异议） | jurisdiction-objection | 张某诉李某民间借贷纠纷管辖权异议案（示例脱敏） | 示例范文（脱敏，仅供格式参考） |
| 11 撤诉申请书（和解后撤诉） | withdrawal | 王某诉赵某房屋租赁纠纷撤诉案（示例脱敏） | 示例范文（脱敏，仅供格式参考） |
| 12 支付令申请书（拖欠货款申请支付令） | payment-order | 某建材公司申请支付令案（示例脱敏） | 示例范文（脱敏，仅供格式参考） |
| 13 调查收集证据申请书（申请法院调取银行流水） | evidence-investigation | 刘某诉孙某民间借贷纠纷调查取证案（示例脱敏） | 示例范文（脱敏，仅供格式参考） |
| 14 律师函（催收股权回购款） | lawyer-letter | 某投资机构委托发函催告案（示例脱敏） | 示例范文（脱敏，仅供格式参考） |
| 15 法律意见书（股权代持关系效力分析） | legal-opinion | 某项目股权代持专项法律意见（示例脱敏） | 示例范文（脱敏，仅供格式参考） |

每篇范文的 front matter 里都记录了参照案例的编号、名称、来源、原审法院与改写说明。01 与 02、03 与 04 分别参照同一案件，构成对照；07 至 15 为脱敏示例范文，用于演示新增文书类型的要素组织，不对应特定真实案件。

## 条号核验

`lws/data/laws.yaml` 是唯一合法的引用来源，收录 47 条现行有效条文，覆盖民事诉讼法、民事诉讼法司法解释、劳动争议调解仲裁法、刑法、刑事诉讼法、民法典与律师法（2026 修正）。每条都记录了核验日期与来源。

文书要素里的 `basis` 引用必须以 key 形式命中该文件；范文正文里以汉字写成的条号，会被提取出来与条号清单比对。两条路径任一出现未登记条号，`lws verify` 与单元测试都会失败。

这里有一个容易踩的坑：**民事诉讼法在 2023 年修正后条号整体位移**。上诉状应当包括的内容由原第 165 条移至**第 172 条**，当事人申请再审由原第 205 条移至**第 210 条**。若按条文数量的位移去推算条号，会分别错写成第 168 条（实为小额诉讼审限）与第 206 条（实为调解协议司法确认）。本仓库一律以现行条文号为准，并在条号解析中对合同条款的「第×条」做了排除，避免把《商品房预售合同》第三十条误判为法条。

## 数据文件

```
lws/data/
  laws.yaml               经核验的法条库（引用白名单，47 条）
  documents/
    complaint.yaml        起诉状的要素模型
    defense.yaml          答辩状
    arbitration.yaml      劳动仲裁申请书
    appeal.yaml           上诉状
    retrial.yaml          再审申请书
    defense-speech.yaml   刑事辩护词
    counterclaim.yaml     反诉状
    preservation.yaml     诉讼财产保全申请书
    evidence-investigation.yaml  调查收集证据申请书
    jurisdiction-objection.yaml  管辖权异议申请书
    withdrawal.yaml       撤诉申请书
    payment-order.yaml    支付令申请书
    enforcement.yaml      强制执行申请书
    legal-opinion.yaml    法律意见书
    lawyer-letter.yaml    律师函
  samples/
    01-complaint-sales.md       范文（含 front matter 来源标注）
    ...
    15-legal-opinion.md
```

每份文书类型包含：`legal_basis`（主要依据）、`structure`（结构顺序）、`elements`（要素清单，带必备与否、命中关键词、依据与说明）、`tips`（写作要点）。

## 范文的来源与改写说明

范文的事实、金额与争议焦点取自公开的人民法院案例库参考案例与最高人民法院指导性案例。改写遵循三条做法：

1. 当事人名称沿用原案例的脱敏写法（如「某科技公司」「李某」），不使用真实主体名称，也不补充原案例未公开的个人信息；
2. 金额、时间、案号等关键事实保留原表述，不作修改，以便读者按编号回查；
3. 每篇范文的写作要点中，说明该案最终的裁判结果与理由，明确指出范文中的主张哪些被采纳、哪些没有，避免给人「照着写就能赢」的误解。例如 03 与 04 所参照的案件，法院最终认定网络主播与公司之间不构成劳动关系，范文的写作要点里写明了这一结果与三点理由。

## 开发

```bash
pip install -e ".[dev]"
python -m pytest -q
```

主分支 95 项测试覆盖法条库结构（含 106 条统一法条库）与中文条号解析、文书要素校验、范文来源标注与自检通过率、法院排版级 DOCX（样式表/页码域/表格/粗体）、金额加总核验与命令行接口。其中两条是质量闸门：`test_every_sample_passes_its_own_check` 要求每篇范文都能通过其所属类型的要素校验；`validate_all` 要求每处法条引用都能在法条库中找到。

## 免责声明

详见根目录 [DISCLAIMER.md](DISCLAIMER.md)。本仓库提供范文、要素清单与校验工具，不构成法律意见。范文是基于公开案例的改写示例，当事人、金额与情节均按脱敏与教学目的处理，不得直接套用于具体案件。文书格式与管辖要求可能因地区与审级而异，正式文书请以受诉机关的要求为准，涉及重大利益的案件应咨询执业律师。

## 许可

MIT
