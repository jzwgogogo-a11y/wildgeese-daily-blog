---
name: wg-blog-daily
description: >-
  WILD GEESE 官网每日博客一条龙流程（选题 → 收集资料 → 核实 → 写英文母版与 7 种译文（图文并茂+数据可视化） → 配封面图与正文配图 → 上传 8 语草稿与全套自检 → 给用户看图确认 → 8 语一起发布 → 逐语线上核对 → 记录）。
  当用户说"写今天的博客""发一篇博客""按博客流程跑一遍""run the daily blog"或类似要求时使用。
  全程由 Antigravity 独立完成（不经过 Claude），但在正式发布上线前，必须先把封面图与正文配图展示给用户看，经用户点头确认后再执行发布。
---

# WILD GEESE 每日博客流程（8 种语言 · SEO & AI GEO + 图文并茂与数据可视化版）

> 2026-11-23 & 2026-11-25 用户决定：
> - "后续更新博客，收集、编写、发布全部在 agy 执行，不通过你（claude）了"
> - "主题范围要更广，只要和工装、防护、静电、阻燃、高可视、行业现象、行业痛点、知识科普、客户痛点都可以"，并加入"**休闲工装、牛仔工装**"（去掉单独的洗护保养类）
> - "**文章要图文并茂，图片可以生成可以收集现成的，数据适当可视化处理**"
> - "**发布前我要看下看图**"（每篇只给用户看一次图，不需 8 种语言分别看）
> - "**8种都出**"：每篇博客都出 **en / zh / es / fr / de / pt / ru / ar** 8 种语言，先写英文母版，同一流程翻成其余 7 种，自检全过一起发布上线。
>
> 规范细则见 [.agents/BLOG_GUIDE.md](../../BLOG_GUIDE.md)，接口见 [tools/blog_api.md](../../../tools/blog_api.md)。本文件是执行步骤，二者冲突时以 BLOG_GUIDE 与用户上述决定为准。

## 0. 开工
1. `git pull --rebase origin main`。
2. 令牌只从 `%USERPROFILE%\.wildgeese\blog.env` 读取，**不写进任何文件、日志、提交、文章**。
3. 不改 `web/`、`site/`、`functions/`、`tools/` 等网站代码；博客内容只走后台接口。工作文件放 `%TEMP%\wg-blog\`，不放进仓库。

---

## 1. 广域选题库（9 大方向按热度加权轮换，不重复）
1. 先运行 `python .agents/skills/wg-blog-daily/scripts/check_post.py list` 查看已发布与草稿文章的 `slug`、语言、状态和标题，确保**不重复已有题目**；同一主题换角度要明显不同。
   - **不得题材重复（2026-12-01 用户原话："把规则里面加入不得题材重复，agy那边也要知道"）**：
     - 查重范围 = `check_post.py list` 输出的**全部**文章：后台已发布 + 草稿（草稿也算占题），以及列表末尾网站代码里的 **6 篇旧文章**（`/BlogSingle` ANSI Class 2 vs Class 3、`/Article2` 看懂反光衣标签、`/Article3` 什么时候需要反光衣、`/Article4` FR/AR/FFR、`/Article5` EN 1149 vs EN 61340、`/Article6` 玻璃微珠 vs 微棱镜反光带）。
     - 新题的**核心问题、主关键词、主对比表/主数据**都不能和任何一篇相同；只换场景、换标题或换语种，但对比的东西、数字和结论一样的，**也算重复**（例：2026-12-01 "道路施工 Class 2 vs Class 3" 与 `/BlogSingle` 重复，已作废不发）。
     - 同一标准的数字可以在别的主题里用一两句带过并内链到原文，但不能再做成主表或主结论。
     - 封面图和正文配图不得复用已发文章用过的图（核对 `F:\大雁跨境\生成图片log\` 与 `web/public/assets/`）。
     - 拿不准算不算重复，先问用户，不要先写。
2. 选题围绕**高可视、安全背心与反光材料、休闲工装与牛仔工装、行业场景制服、客户采购痛点与分销商实操、防雨/防寒/降温季节性工装、女性工装、面料辅料科普、行业法规趋势、各语种本地化**且对 B2B 买家/经销商/安全主管有价值。**2026-11-29 用户决定：删除阻燃（原 B 池）与防静电/洁净（原 C 池）轮换方案**，将腾出的 4 篇配额重新分配给高可视热词款式、行业场景制服（新增 K 池）以及高转化采购/分销商清单（扩充 F 池），每 20 篇按下表分配：

| 顺序 | 主题池 | 每 20 篇 | 热度高、优先使用的写法与方向 | 热度低、少用或只作副词/正文 |
|---|---|---|---|---|
| 1 | **A. 高可视款式与反光技术（Hi-Vis & Reflective）** | 5 | **safety vest**（远高于 hi vis vest）、**hi vis jacket**、**hi vis hoodie / hi vis polo / hi vis sweatshirt**、**surveyor safety vest**（多袋/口袋布局）、**breakaway safety vest**（5 点撕裂防缠绕）、**mesh vs solid safety vest**、**two-tone / black-bottom safety vest**、**reflective tape for clothing**（必须加 for clothing 避开拖车贴）、**ANSI Class 2 vs Class 3**、**EN ISO 20471 class 1/2/3** | `glass bead vs prismatic`（改写为 `types of reflective tape`）、`hi vis colors` |
| 2 | **F. 客户采购痛点、印 Logo 定制与分销商实操（Buyer & Distributor Playbooks）** | 3 | **custom safety vests with logo**、**company uniforms / custom work shirts with logo**（反光标志矢量图/尺寸/位置/审批清单）、**CE marking / CE certificate**（配 `how to check CE certificate`、`notified body`）；大货尺码一致性验货清单、收货标签与文件审核清单、**PPE 分销商线上上架产品数据清单**（SKU/尺码表/箱规/认证包）、小码荧光面积不足、100 件/款起订补货规划 | `workwear supplier`（不做标题主词） |
| 3 | **K. 行业与工种场景制服方案（Industry & Job-Role Uniform Guides）** | 3 | **utility & field service hi vis uniforms**（公用事业与现场服务）、**cold storage / freezer warehouse hi vis**（冷库与冷冻仓库分层）、**road construction / highway crew hi vis**（道路施工）、**warehouse & forklift safety vest**（仓储物流）、**airport ramp / ground crew hi vis**（机场地勤）、**surveyor & site engineer vest**（测绘与监理） | 泛泛而谈“all industries” |
| 4 | **H. 休闲工装与牛仔工装（Casual & Denim Workwear）** | 2 | **work pants**、**work jeans**、**cargo work pants**、**stretch work pants**、**duck canvas jacket**、**utility work shorts** | `workwear fashion`、`work-to-street` 等概念词 |
| 5 | **D. 天气与季节性工装（Weather & Seasonal Gear）** | 2 | **winter work jacket**、**insulated work jacket**、**freezer jacket**、**hi vis rain gear / waterproof work jacket**、**cooling shirts for working outside**（北半球 10–2 月写冬装/冷库/雨衣、5–8 月写透气降温；澳洲季节相反）；`EN 343`、`EN 342` 标题配通俗词 | `EN 14058` 只作正文或副词 |
| 6 | **I. 各语言市场本地化（Local Market Guides）** | 2 | 用当地语言大词做主词：西语 **ropa de trabajo**、**chaleco reflectante homologado**；俄语 **спецодежда**、**сигнальная одежда ГОСТ**；德语 **Warnschutzkleidung Klasse 2 / Klasse 3**；葡语 **roupa de trabalho**、**uniforme de trabalho é EPI**；法语 **vêtements de travail**；阿语 **ملابس عمل** | 先写该语种版本的题目与主词，再出其余语言；当地标准（ГОСТ、巴西 CA/NR-6、SASO 等）必须找到官方原文核对，查不到就不写 |
| 7 | **J. 女性工装（Women’s Workwear & Fit）** | 1 | **women’s work pants**、**womens workwear**、**womens hi vis vest / jacket / hoodie** | `maternity hi vis`（热度 0，只作正文） |
| 8 | **E. 面料工程、辅料与反光工艺科普（Fabric & Component Science）** | 1 | **Cordura fabric**（须注明 Cordura 为注册商标）、**OEKO-TEX**、**oxford fabric**（配 `300D vs 600D`）、**ripstop fabric**、**reflective fabric backing & lamination**（反光面料背衬、热贴覆膜与耐洗性） | `PU vs TPU` 等过细对比只作正文 |
| 9 | **G. 行业现象、法规动态与市场趋势（Industry Trends & Regulations）** | 1 | **OSHA PPE requirements**、**heat stress in workers / for outdoor workers**（必须加限定词避开宠物/家畜）、**EU Safety Gate**（写全称，不写 safety gate） | `BSCI audit`（可偶尔写）、`ppe regulation` |

   **各池可选选题角度**（写作时用上表的热词做标题主词，角度做内容）：
   - **A. 高可视款式与反光技术（Hi-Vis & Reflective）**：EN ISO 20471 / ANSI/ISEA 107 / AS/NZS 1906.4 & 4602.1 等级与场景选型；多袋测绘背心（Surveyor Vest）口袋布局规格（对讲机挂环、工牌袋、平板袋、图纸袋）、5 点撕裂防缠绕背心（Breakaway Vest）、网眼 vs 实心布背心、双色/黑底耐脏款（Two-Tone / Black-Bottom）、高可视卫衣/Polo 衫/套头衫选型；玻璃微珠 vs 微棱镜反光带、车缝布带 vs 分段热帖膜、昼夜/雨雾天可视距离科普、反光衣发黄/掉粉痛点。（标题里"玻璃微珠 vs 微棱镜"改写成 types of reflective tape / reflective tape for clothing）
   - **H. 休闲工装与牛仔工装（Casual & Denim Workwear）**：欧美与澳洲工装"休闲化/日常化"行业趋势、重磅斜纹牛仔工装（Work Denim）与弹力牛仔（Stretch Denim / Cordura 混纺牛仔）在木工/汽修/物流/轻工业中的耐磨与活动自由度对比、多袋工装裤（Cargo Work Pants）/帆布夹克（Duck Canvas）/工装卫衣与法兰绒衬衫的版型痛点（裆部三角加固 Gusseted Crotch、膝部护膝袋 EN 14404、三针埋夹车缝 Triple-Needle Stitching）、年轻一代技工为什么排斥传统呆板制服而偏爱休闲风工装。
   - **F. 客户采购痛点、印 Logo 定制与分销商实操（Buyer & Distributor Playbooks）**：公司制服/印 logo 安全背心定制全流程（反光标志矢量图要求、尺寸限制、印制位置合规与打样审批清单）、如何识破假 CE 证书/非公告机构（Notified Body）证书、大货尺码一致性验货清单（胸围/衣长/袖长公差抽检）、买家收货标签与文件审核清单、PPE 分销商线上上架产品数据清单（SKU 命名、尺码表、箱规、认证包、补货周期）、大货与产前样"货不对板"（克重缩水、反光带降级、色牢度不达标）验收、最小尺码（S 码）荧光面积不够导致抽检扣留、100 件/款起订如何规划多尺码库存。
   - **K. 行业与工种场景制服方案（Industry & Job-Role Uniform Guides）**：公用事业与现场服务人员制服计划清单、冷库与冷冻仓库高可视分层穿搭（兼顾低温保暖与可见性）、道路施工与高速夜间养护（Class 2 vs Class 3）、物流仓储与叉车区背心选型（防缠绕与透气）、机场地勤与港口码头高可视外套方案、野外测绘与工程监理多袋背心配置。
   - **D. 天气与季节性工装（Weather & Seasonal Gear）**：冬季保暖工作夹克/冷库防寒夹克选型（EN 342 / EN 14058）、防雨透气高可视雨衣（EN 343 防水等级与 RET 透气指数、尺码与补货计划）、户外夏季透气网眼/降温衬衫与热应激防护、户外防蚊虫/抗菌整理工装的原理与适用工种。
   - **I. 各语言市场本地化（Local Market Guides）**：西班牙/拉美认证反光背心（chaleco reflectante homologado）与工作服采购习惯、俄罗斯与独联体 ГОСТ 信号服要求、德国 Warnschutzkleidung 等级与使用场景、巴西工装与 EPI（CA 认证）关系、法国工作服定制习惯、中东高温季节工装面料与版型选择；每篇以该语种为母题，标准与法规必须有官方来源。
   - **J. 女性工装（Women’s Workwear & Fit）**：女性穿戴者穿男款不合身的安全隐患、女式高可视背心/夹克/卫衣/工装裤选型（尺码、版型、口袋）、OSHA 关于 PPE 合身的要求、尺码范围与定制版型（网站已写 XS–6XL、可定制版型）。
   - **E. 面料工程、辅料与反光工艺科普（Fabric & Component Science）**：300D 牛津布 vs 600D 牛津布 vs 涤棉斜纹 vs 鸟眼网眼布的克重与耐磨/透气平衡、反光面料背衬（TC/涤纶/弹力背衬）与热贴覆膜工艺确认要点、PU 涂层 vs TPU/PTFE 复合膜、重型拉链与魔术贴在高频工业环境下的损坏痛点、OEKO-TEX Standard 100 无害纺织品认证对贴身工装的意义。
   - **G. 行业现象、法规动态与市场趋势（Industry Trends & Regulations）**：欧美市场抽检通报（如 BSIF 抽检高不合格率、EU Safety Gate 召回分析）、美国 OSHA 建筑业 PPE 合身度新规（女性与大码/小码合身痛点）、高温气候下户外作业人员的热应激（Heat Stress）与轻量化透气工装趋势、供应链 ESG 与 BSCI 社会责任审核在招标中的权重变化。（heat stress 必须写成 heat stress in workers）

3. 找不到扎实的题目或可核实的权威来源 → **当天不发**，在 `.agents/LOG.md` 记一行原因即可，绝不发凑数水文。

---

## 2. 收集与核实资料（零编造红线）
- 每个标准数字、法规要求、统计数据都要有**能打开、能核对原文**的权威来源（ISO/ANSI/标准机构、政府/法规库、EU-OSHA、HSE、NIOSH、BSIF、厂家官方技术参数表等）。**打开原文核对原话**，不要凭记忆。
- 严格规避以下历史错误（T-010 经验教训）：
  - **忠于原文措辞**：来源没说"最主要/最常见"，文章就不能写"最主要/最常见"；原文怎么说就怎么写。
  - **核准产品属性**：产品材质、类型要和厂家说明书完全一致（例如 ORALITE GP 360 是微棱镜，不是玻璃微珠）。
  - **核实不了就不用**：有些权威网站（如 ISO 官网、3M）会拒绝程序访问（返回 403 或超时），这类链接要**用浏览器打开**核对原文，能打开、内容对得上就可以引用；浏览器也打不开（404/已下线）、或打开了却找不到对应原话的，里面的数字**不要用**，只保留通用描述或写"以厂家最新技术参数表为准"。
  - **无来源不写数字**：没有权威来源支撑的型号、次数、温度、百分比一律删掉，改成定性描述。
  - **不写未核实的章节号**：不写标准的条款/章节号（如 Clause X），除非亲眼核对过原文目录。
- **公司信息边界（2026-11-27 更新）**：只用 `CLAUDE.md` 与产品页已确认的信息：
  - 2008 年起生产高可视与防护服装；
  - **产品与企业标准范围**（博客提到我们的产品时**不得超出此范围**）：
    - 高可视款：EN ISO 20471、ANSI/ISEA 107、AS/NZS 1906.4；
    - 阻燃款：NFPA 2112、PPE2、ANSI 107、ASTM F1891/F2733；
    - 防静电衬衫：EN 1149-5；
    - 其余已确认认证：OEKO-TEX Standard 100、BSCI。
  - **严禁写“我们的阻燃服通过 EN ISO 11612 认证”**（用户 2026-11-27 明确要求“暂时不写”）：可以写 EN ISO 11612 标准科普，但不把它和我们的产品挂钩。
  - 起订量：每款 100 件起订（MOQ 100 pieces per style）；
  - 品牌与公司名：英文 `WILD GEESE`（`Suqian Saidebao Technology Co., Ltd.`），中文 `大雁 WILD GEESE`（`宿迁赛得宝科技有限公司`）；
  - 联系信息：电话/WhatsApp `+86 18552709488`（陈波含 Bohan Chen 名片电话 `+86 15050511528`），邮箱 `info@wildgeeseworkwear.com`，地址 `中国江苏省宿迁市宿城区伟业路2号 / No. 2 Weiye Road, Sucheng District, Suqian, Jiangsu, China`，工作时间 `每周 7 天 9:00–18:00`。
  - **严禁写**：产能、工人数、客户名、出货案例、具体价格、交期承诺（如“X 天交货”；即使 `/Project` 页沿用了打样/生产周期说明，博客仍不写交期承诺），也不写“我们都能做 X 工艺/X 次水洗”这类未确认的具体参数承诺（可写“请把您的目标标准、款式或面料要求发给我们，我们核对配置后为您报价”）。

---

## 3. 写作：先英文母版，再翻译 7 种语言（SEO + AI GEO + 图文并茂 + 可视化）

### 3.0 全站统一用词与 8 语核心热词对照（2026-11-29 更新，每篇执行）
1. **高可视主写法用 `hi vis`**（美/英/澳搜索全面领先），正文自然带一次 `high vis`；`high visibility` 只在正式定义里用；**不用 `hi viz`**。
2. **背心类标题优先 `safety vest`**（细分场景配 `surveyor safety vest` / `breakaway safety vest` / `mesh safety vest`），正文再自然带 `hi vis vest` / `reflective vest`。
3. **定制类用 `custom safety vests with logo` / `custom hi vis`**（搜索与询盘转化高于 `hi vis wholesale`）。
4. **标题主词放前半句，`slug` 用英文主词**（例如 `ansi-class-2-vs-class-3-safety-vest`）。
5. **7 种译文严禁按英文主词逐字直译**：翻成 `zh / es / fr / de / pt / ru / ar` 时，**标题前半句与首段必须套用下表对应语种的当地高热搜索词**（并参考 `web/src/i18n/*.json` 保持全站术语一致），标准编号保持英文原文。
6. **热词要进首段速答框和正文，每种语言 2–3 处（2026-11-30 用户决定，原话"把在首段速答和正文里自然地加入这些热搜词，每种语言加 2 到 3 处这种逻辑加到这个skills里"）**：
   - 除标题外，下表对应语种的热词（含英文 `hi vis`）要**在首段速答框 `<blockquote>` 里出现 1 次，正文再自然出现 1–2 次**，合计 2–3 处，不堆砌；
   - 偏技术的写法（如 `cinta retrorreflectante`、`bande rétro-réfléchissante`、`faixa retrorrefletiva`）可以保留在定义或参数句里，但**同一篇里必须同时出现当地热搜写法**（`cinta reflectante`、`bande réfléchissante`、`faixa refletiva`）；阿拉伯语按表里的词形写（如 `عالي الوضوح`）；
   - 给**已发布旧文**补热词时：**不改标题、不改网址（slug）、不改任何数字**，只在速答框和正文里补；改完重跑 `check` 与 `live`。
   
   下表为各语种热词：

| 品类/主题 | `en`（英语） | `zh`（中文） | `es`（西班牙语） | `fr`（法语） | `de`（德语） | `pt`（葡萄牙语） | `ru`（俄语） | `ar`（阿拉伯语） |
|---|---|---|---|---|---|---|---|---|
| **安全背心** | `safety vest` | `反光安全背心` | `chaleco reflectante` | `gilet haute visibilité` | `Warnweste` | `colete refletivo` | `сигнальный жилет` | `سترة عاكسة`（正文可带 `فست عاكس`） |
| **多袋测绘背心** | `surveyor safety vest` | `多袋测绘反光背心` | `chaleco de topógrafo reflectante` | `gilet multipoches haute visibilité` | `Warnweste mit Taschen` | `colete refletivo multipolso` | `сигнальный жилет с карманами` | `سترة عاكسة متعددة الجيوب` |
| **撕裂防缠绕背心** | `breakaway safety vest` | `撕裂式防缠绕背心` | `chaleco reflectante desprendible` | `gilet haute visibilité détachable` | `Abreiß-Warnweste` | `colete refletivo destacável` | `сигнальный жилет с разрывной застежкой` | `سترة عاكسة سريعة الفك` |
| **高可视夹克** | `hi vis jacket` | `高可视反光夹克` | `chaqueta alta visibilidad` | `veste haute visibilité` | `Warnschutzjacke` | `jaqueta alta visibilidade` | `сигнальная куртка` | `جاكيت عاكس عالي الوضوح` |
| **高可视卫衣/Polo** | `hi vis hoodie / hi vis polo` | `高可视卫衣 / 反光 Polo 衫` | `sudadera / polo alta visibilidad` | `sweat / polo haute visibilité` | `Warnschutz Hoodie / Poloshirt` | `moletom / polo alta visibilidade` | `сигнальная толстовка / поло` | `هودي / بولو عالي الوضوح` |
| **冬季/冷库工作夹克** | `winter work jacket / freezer jacket` | `冬季保暖工作夹克 / 冷库防寒服` | `chaqueta de trabajo invierno` | `veste de travail hiver` | `Winterarbeitsjacke` | `jaqueta de trabalho inverno` | `зимняя рабочая куртка / зимняя спецодежда` | `سترة عمل شتوية / ملابس عمل شتوية` |
| **高可视防雨衣** | `hi vis rain gear / waterproof work jacket` | `高可视防水雨衣` | `ropa de lluvia alta visibilidad` | `vêtement de pluie haute visibilité` | `Warnschutz Regenjacke` | `capa de chuva refletiva` | `влагозащитный сигнальный костюм` | `معطف مطر عاكس للعمل` |
| **工装裤/牛仔工装** | `work pants / cargo work pants / work jeans` | `多袋工装裤 / 牛仔工装裤` | `pantalón de trabajo` | `pantalon de travail` | `Arbeitshose` | `calça de trabalho` | `рабочие брюки` | `بنطلون عمل` |
| **女性工装** | `womens hi vis / women's work pants` | `女式高可视工装 / 女式工装裤` | `ropa de trabajo mujer` | `vêtement de travail femme` | `Damen Arbeitskleidung / Warnschutz` | `roupa de trabalho feminina` | `женская спецодежда` | `ملابس عمل نسائية` |
| **印 Logo 定制工装** | `custom safety vests with logo / custom work uniforms` | `印 Logo 定制工装 / 定制反光背心` | `ropa de trabajo personalizada con logo` | `vêtements de travail personnalisés` | `Arbeitskleidung mit Logo` | `uniforme personalizado com logo` | `спецодежда с логотипом` | `ملابس عمل بطباعة شعار`（正文可带 `يونيفورم`） |
| **服装反光带** | `reflective tape for clothing` | `服装用反光带` | `cinta reflectante para ropa` | `bande réfléchissante textile` | `Reflexstreifen für Kleidung` | `faixa refletiva para roupas` | `световозвращающая лента для одежды` | `شريط عاكس للملابس` |
| **工作服 / 劳保服总称** | `hi vis workwear / PPE workwear` | `高可视工作服 / 防护工装` | `ropa de trabajo / EPI` | `vêtements de travail / EPI` | `Warnschutzkleidung / Arbeitskleidung` | `roupa de trabalho / EPI` | `спецодежда / СИЗ` | `ملابس عمل / ملابس السلامة` |

### 3.1 8 语言统一元数据与本地化约定
- **8 语共用同一个 `slug`**：英文小写短横线（3–7 个词，含核心关键词）。
- 长度：`title` 中英文 ≤60 字符，其他 6 种语言 ≤75 字符；`description` 全语言 ≤155 字符；`excerpt` 1–2 句话摘要；`tags` 3–4 个对应语言标签。
- 正文用 `<h2>` / `<h3>` 分段；文末参考资料区保留至少 3 个可查权威来源外链。
- **各语言统一 FAQ `<h2>` 标题、内链与速答框写法**（后台 `extractFaq` 与 `check_post.py` 依赖这些固定写法）：

| `lang` | 统一 FAQ `<h2>` 标题（必用） | 速答框前缀（`<blockquote><strong>...</strong>`） | 产品页 / 联系页内链 |
|---|---|---|---|
| `en` | `Frequently asked questions` | `Quick answer:` | `/Project.html`, `/Contact.html#quote-form` |
| `zh` | `常见问题`（或 `常见问题解答 (FAQ)`） | `核心结论：` | `/Project-zh.html`, `/Contact-zh.html#quote-form` |
| `es` | `Preguntas frecuentes` | `Respuesta rápida:` | `/Project-es.html`, `/Contact-es.html#quote-form` |
| `fr` | `Questions fréquentes` | `Réponse rapide :` | `/Project-fr.html`, `/Contact-fr.html#quote-form` |
| `de` | `Häufig gestellte Fragen` | `Kurzantwort:` | `/Project-de.html`, `/Contact-de.html#quote-form` |
| `pt` | `Perguntas frequentes` | `Resposta rápida:` | `/Project-pt.html`, `/Contact-pt.html#quote-form` |
| `ru` | `Часто задаваемые вопросы` | `Краткий ответ:` | `/Project-ru.html`, `/Contact-ru.html#quote-form` |
| `ar` | `الأسئلة الشائعة` | `الإجابة السريعة:` | `/Project-ar.html`, `/Contact-ar.html#quote-form` |

### 3.2 翻译与一致铁律（英文母版 → zh / es / fr / de / pt / ru / ar）
1. **先写完并核实英文母版（800–1500 词）**，确认母版的所有数字、单位、标准号、来源链接无误后，再翻译成其余 7 种语言。
2. **数字与标准编号严禁改动**：译文正文中出现的**所有阿拉伯数字与标准编号集合必须与英文母版完全一致**（不要擅自四舍五入、换算、增删数字或修改年份/起订量 `100` /标准号；统一使用阿拉伯数字 `0-9`，**不要**把数字写成英文单词或东阿拉伯数字 `٠-٩`）。
3. **术语与网站现有用语对齐**：尽量与 `web/src/i18n/<code>.json` 用语保持一致（如标准编号 `EN ISO 20471`、`ANSI/ISEA 107`、品牌 `WILD GEESE` 保留英文原文）。
4. **不可残留整句英文**：7 种译文的标题、摘要、描述、正文及图片 `alt` 必须完全翻译成目标语言（仅保留标准编号、品牌名、邮箱、网址等专有名词）。
5. **阿拉伯语（`ar`）RTL 排版的特殊要求**：
   - 整页由后台套用 `<html lang="ar" dir="rtl">` 与 RTL Bootstrap，正文只写阿拉伯语文本和标准 `0-9` 数字；
   - 标准编号、电话号码等从左向右字符可用 `<bdi dir="ltr">EN ISO 20471</bdi>` 包裹防双向乱序（后台清洗器已保留 `<bdi>` 与 `dir="ltr"`），**不要使用**东阿拉伯数字 `٠١٢٣٤٥٦٧٨٩`。

### 3.3 AI 搜索优化（GEO 四件套，8 语通用）
1. **首段速答框（`<blockquote>`）**：正文第一段使用本地化 `<blockquote><strong>...</strong> ...</blockquote>`。
2. **结构化对比表 + 核对清单**：正文至少包含 **1 张 HTML `<table>` 对比表**（表头用 `<tr style="background:var(--primary-color,#FD8C4E);color:#fff;">`）和 **1 组采购/核对清单（`<ol>` 或 `<ul>`）**。
3. **文末 FAQ 常见问题模块（必含 3 个真实买家问题）**：使用上表规定的对应语言 `<h2>` 标题，用白底边框卡片（`<div class="bg-white border rounded-4 p-4 mb-3">`）配合 `<h3>` 或 `<h4>` 问题 + `<p>` 回答（后台自动解析生成 `FAQPage` 结构化数据）。
4. **站内内链闭环**：链向上表对应语言的产品页与联系页，并尽可能内链同语言的已发布旧文章。

### 3.4 图文并茂（正文内至少插入 2 张配图，8 语共用图片、翻译 `alt`）
- 除顶部封面大图外，正文内部必须穿插至少 2 张配图；8 种语言**共用同一套图片 URL**，只需把 `cover_alt`、正文 `<img>` 的 `alt` 和图注文字翻译成对应语言。
- 排版组件示例：
  ```html
  <div class="row g-3 my-4">
    <div class="col-md-6">
      <div class="bg-white border rounded-4 p-3 h-100 text-center">
        <img src="/media/YYYY-MM-DD/fig1.webp" alt="Clear description of image 1" class="img-fluid rounded-3 mb-2" style="aspect-ratio:4/3;object-fit:cover;width:100%;" width="800" height="600" loading="lazy" decoding="async">
        <strong class="d-block">Title / Spec A</strong>
        <span style="font-size:14px;">Concise explanation of material, stitching or use case.</span>
      </div>
    </div>
    <div class="col-md-6">
      <div class="bg-white border rounded-4 p-3 h-100 text-center">
        <img src="/media/YYYY-MM-DD/fig2.webp" alt="Clear description of image 2" class="img-fluid rounded-3 mb-2" style="aspect-ratio:4/3;object-fit:cover;width:100%;" width="800" height="600" loading="lazy" decoding="async">
        <strong class="d-block">Title / Spec B</strong>
        <span style="font-size:14px;">Concise explanation of material, stitching or use case.</span>
      </div>
    </div>
  </div>
  ```

### 3.5 数据可视化处理（每篇至少 1 处可视化组件，8 语同数值、译标签）
- 后台清洗器会过滤 `<svg>`、`<canvas>` 和 `<script>`，统一采用 **HTML + 行内 CSS 可视化组件**（水平条形对比图或 3 栏 KPI 数据卡片）：
  ```html
  <div class="bg-white border rounded-4 p-4 my-4">
    <h4 class="h6 fw-bold text-uppercase mb-3">Visual Data: Minimum Fluorescent Background Area by Class (EN ISO 20471)</h4>
    <div class="mb-3">
      <div class="d-flex justify-content-between mb-1" style="font-size:14px;"><strong>Class 3</strong><span>0.80 m² (100%)</span></div>
      <div style="background:#EEF2F6;border-radius:8px;height:14px;overflow:hidden;"><div style="background:#FD8C4E;width:100%;height:100%;border-radius:8px;"></div></div>
    </div>
    ...
  </div>
  ```
- **数据可视化铁律**：图表中每个数字必须来自第 2 节核实过的权威来源，且 8 种语言图表中的数字必须与英文母版完全一致。

---

## 4. 封面图与正文配图处理（双尺寸上传 + 本地存档）
- **画面规范**：封面图为 16:9 横图，正文配图为 4:3 或 16:9，均须遵守 BLOG_GUIDE 第 6 节——无任何文字/字母乱码、无别家品牌 logo、无可辨认的真人正脸、无水印。
- **双尺寸上传封面图**：
  - 每次上传封面图时，调用 `/api/admin/media` 上传两张 WebP（8 种语言共用）：
    1. 封面主图（1600×900）：`<YYYY-MM-DD>/<slug>.webp`
    2. 列表缩略图（800×450）：`<YYYY-MM-DD>/<slug>-800.webp`
  - 正文配图转为 WebP（建议宽 800–1200px）上传到 `<YYYY-MM-DD>/<slug>-fig1.webp`、`<slug>-fig2.webp`。
- **本地存档**：所有新生成的封面图与配图同步存一份到 `F:\大雁跨境\生成图片\blog\`（若该盘不可写则存 `%USERPROFILE%\Pictures\wildgeese-blog\`）。

---

## 5. 上传 8 语草稿并运行 `check_post.py` 全检
1. 调用 `POST /api/admin/posts` 依次创建 `en`、`zh`、`es`、`fr`、`de`、`pt`、`ru`、`ar` 共 8 个语言版本（**全部使用同一个 `slug`，状态必须设为 `status: "draft"`**）。
2. 运行自检脚本，**必须 8 种语言全部 PASS（0 failed）**：
   ```powershell
   python .agents/skills/wg-blog-daily/scripts/check_post.py check <slug>
   ```
   自检项涵盖：
   - 8 种语言草稿齐全（缺一即失败）；
   - 标题/描述长度、摘要、`cover_alt`、`tags` 非空；
   - 访客访问草稿返回 `404`，带令牌访问 `?preview=1` 返回 `200`，渲染模板语言与阿拉伯语 `dir="rtl"` 正确，且 `FAQPage` JSON-LD 可读出；
   - 英文词数合理（800–1500 词左右）；
   - GEO 四件套、各语言统一 FAQ `<h2>` 标题、本地化内链、≥2 张正文配图（200 且 `alt` 非空）、数据可视化组件、封面主图与 `-800.webp` 缩略图 200、外部来源 ≥3；
   - **一致性与译文质量**：7 种译文的数字与标准编号集合必须与英文母版完全一致、无整句英文残留、阿拉伯语无东阿拉伯数字且含阿拉伯字符、8 语均无未确认公司信息禁用词。
3. **任何一种语言不过自检 → 立即修复，不得带病进入下一步。**

---

## 6. 【必停卡点】发布前先给用户看图确认
> **重要规则（2026-11-23 用户要求："发布前我要看下看图"）**：8 种语言草稿自检全部 PASS 后，**严禁直接发布上线**！必须先停下来向用户展示封面图与正文配图（每篇只给用户看一次图，不需 8 种语言各看一次）。

1. 在回复中向用户展示并说明：
   - 附上封面图及正文配图的本地文件链接，说明哪些是新生成的、哪些选自真实素材库；
   - 英文及中文标题、`slug`、选题方向、可视化图表形式、3–4 条核心要点；
   - 引用了哪几个权威来源、`check_post.py check <slug>`（8 语全部 PASS）结果；
   - 预览链接（`/blog/<slug>?preview=1`、`/zh/blog/<slug>?preview=1`、`/es/blog/<slug>?preview=1` … `/ar/blog/<slug>?preview=1`）。
2. 询问用户：**"封面图、正文配图和 8 种语言草稿已就绪并自检通过，请您看下图片是否满意？确认无误后我立即发布上线（如需换图或调整内容请告诉我）。"**
3. **结束当前回合，等待用户回复**。

---

## 7. 正式发布、逐语线上核对与记录（用户看图同意后执行）
1. 运行一键发布命令（脚本会先重跑 8 语全检，**8 种语言全过才全部发布，任何 1 种失败则全不发并退出**）：
   ```powershell
   python .agents/skills/wg-blog-daily/scripts/check_post.py publish <slug>
   ```
2. 运行线上核对命令，确认全部 PASS（8 个文章网址 200 + 8 条 `hreflang` + `x-default`、8 个列表页出现卡片、`/sitemap.xml` 收录 8 个网址、封面图 200）：
   ```powershell
   python .agents/skills/wg-blog-daily/scripts/check_post.py live <slug>
   ```
3. 发现任何线上问题：立即用接口改正或取消发布（`python .agents/skills/wg-blog-daily/scripts/check_post.py unpublish <slug>`），并在 LOG 记录。
4. **记录并推送**：
   - 在 `.agents/LOG.md` 追加一行：`- 日期 | agy | blog | 英文标题 | /blog/<slug> (8语) | 来源 N 个`；
   - 每周一额外追加一行小结（本周篇数、缺资料待用户提供的题目）；
   - `git add .agents/LOG.md && git commit -m "blog: publish <slug>" && git pull --rebase origin main && git push origin main`。

---

## 需要停下来问用户的情况汇总
1. **每次发布前看图确认（必停）**：8 语草稿与配图传好、自检全过后，停下给用户看图（每篇 1 次），等用户点头后再发布。
2. **需要公司未确认的信息**：跳过该题或删掉该说法，在 LOG 记"待用户提供"，不要编造。
3. **接口报错、令牌失效、需要登录 Cloudflare**：停下并告诉用户具体错误原因。
