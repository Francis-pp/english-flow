# 现代英美口语风格指南（Style Guide）

Step 2 生成每日故事与朗读提示前**必读本文件**。目标是让每一篇短故事听起来像 25–35 岁纽约 / 伦敦年轻人的真实生活切片，而不是翻译腔、雅思范文或老派言情。

---

## 一、避雷对照表（20 组）：中式 / 老派教科书 vs 现代英美口语

覆盖暧昧试探、情绪反应、拒绝边界、冷幽默吐槽、约见发消息五类高频场景，专门治「小莎士比亚味」和「雅思书面腔」。

| # | 场景 | ❌ 避雷（中式 / 老派 / 书面） | ✅ 现代英美口语 | 语感差异 |
|---|------|-------------------------------|----------------|----------|
| 1 | 暧昧试探 | I have a favorable impression of you. | I'm kinda into you. | 前者像相亲简历；后者克制又有好感，留了台阶 |
| 2 | 暧昧试探 | Do you feel the same way about me? | Are we on the same page here? | 后者带点成年人确认信号的轻巧试探 |
| 3 | 暧昧试探 | You are giving me confusing clues. | You're sending mixed signals. | 母语者高频固定搭配，比 *confusing clues* 顺耳十倍 |
| 4 | 暧昧试探 | Don't flatter me so much with sweet words. | Stop flirting with me—or at least do it better. | 接得住调情又带点互损，不发腻 |
| 5 | 情绪反应 | Don't think too much about what I said. | Don't read too much into it. | 比 *think too much* 精准指出「别过度脑补潜台词」 |
| 6 | 情绪反应 | I felt very embarrassed when he said that. | I wanted the floor to swallow me up. / That was so awkward. | 真实反应更轻更画面化，不用干瘪的 *embarrassed* |
| 7 | 情绪反应 | I was shocked and couldn't speak. | It totally threw me off. | 强调「被打乱节奏、一时接不住话」 |
| 8 | 情绪反应 | Please stay calm and don't look nervous. | Just play it cool. | 简短有力，约会 / 谈判 / 装没事都通用 |
| 9 | 拒绝边界 | I am afraid I must decline your invitation tonight. | Can I take a rain check? | 拒绝但不把话堵死，比 *decline* 有人情味 |
| 10 | 拒绝边界 | I don't want to talk about this topic anymore. | Let's drop it. / I'm not getting into this tonight. | 划边界干净利落，不带公文腔 |
| 11 | 拒绝边界 | You are being too aggressive in pursuing me. | You're coming on a little strong. | 委婉踩刹车，既点明对方用力过猛又不羞辱人 |
| 12 | 拒绝边界 | I disagree with your opinion. | Yeah, I'm not buying it. / Not sure about that one. | 前者戳破借口，后者柔和反对，都像真话 |
| 13 | 调侃吐槽 | You are just teasing me for amusement. | You're just messing with me. (US) / winding me up. (UK) | 分别对应美式与英式日常高频互损 |
| 14 | 调侃吐槽 | Stop avoiding the real question! | Quit beating around the bush. / Just spit it out. | 带情绪推进力，适合熟人或推拉对白 |
| 15 | 调侃吐槽 | He doesn't understand the atmosphere here. | He can't read the room. | 吐槽「没眼力见」的唯一标配短语 |
| 16 | 调侃吐槽 | I don't believe you'll actually do that. | Fine, I'm calling your bluff. | 拆穿虚张声势，自带一点挑衅的笑意 |
| 17 | 调侃吐槽 | That is so absurd and unbelievable. | Give me a break. / You're having a laugh. (UK) | 前者美式翻白眼，后者英式冷幽默 |
| 18 | 约见消息 | Shall we leave this place now? | Ready to call it a night? | 深夜转场 / 收尾最自然的一句 |
| 19 | 约见消息 | I will contact you when I arrive home. | Text me when you get in. | *get in* 比 *arrive home* 地道太多 |
| 20 | 约见消息 | Wait a moment, I need to tell you something. | Hold on, I gotta tell you something. / Wait—real quick. | 抢话头、留悬念的真实口语节奏 |

---

## 二、难度分级校准（`profile.json` → `level`）

目标词块决定「今天学什么」，**背景叙述的复杂度**决定「是不是 i+1」。把背景生词率死锁在 **5%–10%**。

| 等级 | 背景句法与节奏 | 非目标词上限 | 潜台词密度 | 示范调性 |
|------|----------------|--------------|------------|----------|
| `A2-B1` | 短句为主（8–14 词），时间顺序清晰，少用嵌套从句与倒装 | 高频生活词（NGSL-S / NGSL 核心范围）；避免冷门动词或文化梗 | 低—中：情绪可借简单动作与直白对白点明（*she smiled awkwardly*） | 清爽美剧日常感（*Friends* 轻快版） |
| `B1-B2`（默认） | 短中句交替，穿插打断、停顿与省略主语的对白（*Fair point.*） | 常规成年人口语词（COCA spoken 常见范围），可夹杂 1–2 个鲜活画面动词（*glanced*, *muttered*） | 中：一半话靠表情、停顿和反话表达 | 纽约独立电影 / 深夜公寓聊天感 |
| `B2-C1` | 节奏更有弹性，善用反讽、冷面幽默、倒挂短语与省略句 | 允许精准形容词与地道英美微词（*deadpan*, *appalling*, *misting*, *unbothered*），但绝不炫技堆 GRE 书面词 | 高：人物嘴硬心软、话里有话，不替读者解释笑点 | *Fleabag* / *Succession* 克制版 |

---

## 三、写作与语感铁律

1. **篇幅与聚类**：严格控制在 **250–300 词**。只选**语义能自然凑成同一场戏**的目标词块，加粗标注 `**like this**`。凑不进来的词块**宁可跳过留到明天，绝不硬塞**。
2. **自然缩略，不硬演口音**：
   - 正常缩略必用：`I'm`, `didn't`, `you're`, `it's`, `wouldn't`, `should've`, `let's`。
   - 对白里可偶尔点缀 `kinda`, `gonna`, `pretty much`（每篇 1–3 处点到为止）；叙述句保持干净，不要满篇 `gonna / wanna / gotta` 显得刻意油腻。
3. **口语填充与微停顿**：适度用 `Wait—`, `Honestly,`, `I mean,`, `Look,`, `Alright,`, `Fair enough.` 和破折号制造真人说话的换气感。
4. **情绪克制（PG-13 成人张力）**：
   - 靠**微动作、视线、留白、反话**制造拉扯（例如膝盖轻碰到没挪开、吧台水渍转圈、把伞推过去）。
   - 严禁廉价网文/古早言情腔（禁止 *his dark orbs smoldered*, *her heart fluttered wildly*, *a passionate tremor*）。
5. **题材轮换**：默认 **都市暧昧张力 / 深夜酒吧或公寓对白**；每 3–4 次主动轮换一次 **职场微暗流** 或 **朋友间犀利互损**，防止感官疲劳。
6. **「怎么读才地道」提示规范（3–5 条）**：
   - 只抓最影响听感和语气的 **连读、失爆、弱读、重音位置与说话态度**。
   - **禁止堆满屏 IPA 音标**；用粗体 + 简单谐音/断拍符号（如 `play it cool` → `play-yit COOL`）让用户扫一眼就能跟读。

---

## 四、标杆范文（2 篇）

### 范文 1｜美式 · 都市暧昧张力（`B1-B2`，260 词）

The bar was half-empty by midnight, which meant the bartender had stopped pretending he wasn't waiting to lock up. Maya traced the wet ring under her glass, trying to **play it cool** even though Ethan had been leaning closer than usual for the last forty minutes.

"You've been quiet," he said, resting one elbow on the counter. "Should I be worried?"

"You wish," she shot back, barely managing to **keep a straight face**. "I'm just trying to figure out if you're actually flirting or just bored."

Ethan laughed, low and unhurried. "Wait—am I really sending **mixed signals**? I literally walked across Brooklyn in the rain to meet you."

"Yeah, well, you also spent half the night talking about your roommate's cat."

"Fair point. I panicked." He slid his napkin aside, his knee brushing hers under the stool. Neither of them moved it back. "Honestly, I didn't want to **come on too strong** and make it weird."

Maya tilted her head, studying him. For a guy who always had a comeback ready, he looked almost nervous. It softened her, just a little. "You're **overthinking it**," she murmured. "If I wasn't interested, I wouldn't still be sitting here after last call."

He let out a slow breath and smiled—smaller this time, real. "Good to know. Ready to **call it a night** before the bartender actually kicks us out?"

Outside, the street smelled like wet asphalt and warm bread from the bakery down the block. "No umbrella?" she teased, stepping right into his side.

"Guess you'll just have to stand closer."

**怎么读才地道：**
- **`play it cool`**：`play-yit` 连起来轻轻滑过，`t` 别爆破，重音稳稳落在 **COOL** 上，压低声音带点“装作毫不在意”的松弛感。
- **`Wait—am I really sending mixed signals?`**：`Wait` 之后留半拍急刹车，后面语速加快，句尾音调微扬，透出“不会吧我表现这么差？”的哭笑不得。
- **`come on too strong`**：`come on` 连读成 `kə-mon`，重点砸在 **STRONG**，前面 `didn't want to` 吞得越轻（近乎 `didn't wanna`）越像真心话。
- **`I wouldn't still be sitting here`**：重音在 **still** 上，拉长一点元音——这是全段最核心的潜台词，比直接说 *I like you* 杀伤力大得多。

---

### 范文 2｜英式 · 冷幽默吐槽与克制拉扯（`B2-C1`，248 词）

It took roughly ten minutes of dinner before Hannah realised everyone at the table was pretending not to notice Oliver's appalling mood. His flatmate had spent half an hour boasting about a promotion, completely failing to **read the room**, while Oliver sat nursing a flat gin and tonic like a Victorian ghost.

Out on the balcony afterwards, Hannah handed him a fresh glass. "Bit brutal in there," she said lightly.

"Oh, I'm thrilled for him," Oliver replied, completely deadpan. "Truly. I just love hearing about synergy on a Friday night."

She snorted. "Alright, stop trying to **brush it off**. You've been staring at that brick wall since starters."

He paused, leaning against the damp railing, and finally dropped the act. "Fine. He got the role I didn't even know was open. Bit grim, honestly."

"That's rough," Hannah said—not syrupy, just steady. Then, because silence between them never lasted long, she added, "Though you did keep saying you hated that team. Tell me you weren't secretly gunning for it."

A flicker of a grin crossed his face. "Careful. You're about to **call my bluff**."

"Someone has to. You've been **beating around the bush** since October."

He glanced sideways at her, rain misting his jacket collar. "You're terrifying when you're right, you know."

"And yet you still let me steal your umbrella," she said, lifting an eyebrow. "Quit **winding me up** and admit you're applying somewhere better."

"Maybe on Monday," Oliver conceded. "Tonight I'd rather just stay out here."

**怎么读才地道：**
- **`Oh, I'm thrilled for him. Truly.`**：英式冷反讽的精髓是**音调平、别夸张**——`thrilled` 和 `Truly` 都用冷淡陈述句降调落地，越一本正经越好笑。
- **`Bit brutal in there.`**：句首直接省掉 *It was a*，`Bit` 的 `t` 轻收停顿，语尾轻松微降，是典型的英式轻描淡写（understatement）。
- **`brush it off` / `read the room`**：`brush-i-toff` 连成一拍，尾音干脆；`read the ROOM` 把 `the` 弱成几乎听不见的轻音 `ðə`。
- **`Maybe on Monday.`**：`Maybe` 微微拖拍留白，后半句轻声落下来——整段没说一句情话，但重音放缓就能读出“不想走”的余韵。
