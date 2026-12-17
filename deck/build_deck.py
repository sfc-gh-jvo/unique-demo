import re

head = open('/tmp/_head.html').read()
tail = open('/tmp/_tail.html').read()
logo = open('/tmp/_logo.svg').read()

head = head.replace('<title>[Deck Title] - [Deck Type]</title>', '<title>Black Friday, 2:00 AM - UNIQUE x Snowflake</title>')
head = re.sub(r'\{"generated".*?\}', '{"generated":"2026-12-16","intent":"Customer demo deck for UNIQUE: how Snowflake handles the Black Friday peak, live visibility, and promo ROI","sections":["Cover","What you told us","Three things break","Today vs tomorrow","See it as it lands","Live not tomorrow","The peak","Did the promos pay","POC","Three things to remember"]}', head, count=1, flags=re.S)

extra_css = """
    /* Dark stat band (deck-guide section 3) */
    .stat-band { display: grid; grid-template-columns: repeat(4, 1fr);
      gap: clamp(0.75rem, 1.5vw, 1.5rem);
      padding: clamp(1.25rem, 2.6vh, 2.1rem) clamp(1.5rem, 2.5vw, 2rem);
      background: linear-gradient(135deg, var(--midnight), var(--mid-blue)); border-radius: 12px; }
    .stat-band.three { grid-template-columns: repeat(3, 1fr); }
    .stat-num { font-size: clamp(32px, 4.5vw, 56px); font-weight: 800; color: var(--snowflake-blue); line-height: 1; margin-bottom: 0.5rem; }
    .stat-label { font-size: clamp(13px, 1.2vw, 16px); color: rgba(255,255,255,0.82); line-height: 1.4; }
    .note { font-size: clamp(12px, 1.1vw, 14px); color: var(--medium-gray); margin-top: clamp(0.8rem, 1.8vh, 1.2rem); }
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: clamp(0.8rem, 1.5vw, 1.4rem); align-content: start;
      margin-top: clamp(1rem, 2.4vh, 1.7rem); }
    .today { background: var(--surface-card); border-radius: 10px; border: 1px solid rgba(91,91,91,0.18);
      border-left: 3px solid var(--medium-gray);
      padding: clamp(0.9rem, 2vh, 1.35rem) clamp(0.9rem, 1.5vw, 1.25rem); }
    .today .faq-q { color: var(--medium-gray); }
    #s8 .use-table { grid-template-columns: 1.3fr 1fr 1fr 1.7fr; }
    #s4 .flow-step, #s9 .flow-step { min-height: calc(5 * clamp(12px, 1.2vw, 15px) * 1.5 + 4rem); }
    @media (max-width: 900px) { .stat-band, .stat-band.three, .two-col { grid-template-columns: 1fr; } }
"""

slides = []

slides.append(f"""
  <section class="slide active" id="s1">
    <div class="cover">
      <div class="cover-mark a1">{logo}<span>UNIQUE x Snowflake</span></div>
      <h1 class="cover-title a2">BLACK FRIDAY,<br /><span class="accent">2:00 AM</span></h1>
      <p class="cover-subtitle a3">The 72 hours that make UNIQUE's year - seen as they happen, steady at the peak, and measured the morning after.</p>
      <p class="cover-meta a4">Live demo &nbsp;&middot;&nbsp; Synthetic data shaped like UNIQUE &nbsp;&middot;&nbsp; Behavior, not a benchmark</p>
    </div>
  </section>""")

slides.append("""
  <section class="slide" id="s2">
    <div class="content-slide">
      <h2 class="slide-title a1">What You <span class="accent">Told Us</span></h2>
      <p class="slide-subtitle a1">Six pains from discovery. Black Friday is when all of them hit at once.</p>
      <div class="faq-grid">
        <div class="faq a2"><div class="faq-q">"Netezza is at capacity."</div><div class="faq-a">SQL Server marts were built as a workaround, so every new question means another copy of the data.</div></div>
        <div class="faq a2"><div class="faq-q">"We had a business-impacting outage."</div><div class="faq-a">Four weeks ago. Recovery depended on people, not the platform.</div></div>
        <div class="faq a3"><div class="faq-q">"500 Power BI users, and it slows down when they all log in."</div><div class="faq-a">Concurrency peaks exactly when the business most needs answers.</div></div>
        <div class="faq a3"><div class="faq-q">"Our clickstream JSON is unusable."</div><div class="faq-a">Web and app behavior is there, but analysts cannot query it without engineering work first.</div></div>
        <div class="faq a4"><div class="faq-q">"We only see yesterday."</div><div class="faq-a">Overnight batch means decisions on the busiest night are made on last night's numbers.</div></div>
        <div class="faq a4"><div class="faq-q">"A competitor's breach is in the news."</div><div class="faq-a">Opening data up to more people only works if access is provably controlled.</div></div>
      </div>
    </div>
  </section>""")

slides.append("""
  <section class="slide" id="s3">
    <div class="content-slide">
      <h2 class="slide-title a1">At 2:00 AM, <span class="accent">Three Things Break</span></h2>
      <p class="slide-subtitle a1">The doorbusters go live and traffic hits 19 times a normal hour. Here is what the team is up against.</p>
      <div class="ask-grid">
        <div class="ask-card a2"><div class="ask-who">The dashboards</div><div class="ask-q">"Why is the report still loading?" - 500 people open it in the same minute.</div><div class="ask-num">Slow</div><div class="ask-src">Capacity sized for an average night</div></div>
        <div class="ask-card a3"><div class="ask-who">The numbers</div><div class="ask-q">"Are the doorbusters selling?" - the latest batch ran before the event started.</div><div class="ask-num">Yesterday's</div><div class="ask-src">Overnight batch pipeline</div></div>
        <div class="ask-card a4"><div class="ask-who">The promotions</div><div class="ask-q">"Did they make money?" - marketing and finance each have a different answer on Monday.</div><div class="ask-num">Unknown</div><div class="ask-src">Separate marts, separate logic</div></div>
      </div>
      <div class="punch a5">The night that makes the year is the night the platform is <span class="accent">least able to help</span>.</div>
    </div>
  </section>""")

slides.append("""
  <section class="slide" id="s4">
    <div class="content-slide">
      <h2 class="slide-title a1">From Overnight Copies to <span class="accent">One Governed Platform</span></h2>
      <p class="slide-subtitle a1">Same sources, same Power BI users. What changes is everything in between.</p>
      <div class="flow">
        <div class="flow-step lead a2"><div class="flow-order">LAND</div><div class="flow-name">Files arrive as they are</div><div class="flow-desc">Orders, POS, and raw clickstream JSON land from your Azure storage. No schema needed up front.</div></div>
        <div class="flow-connector a2">&rarr;</div>
        <div class="flow-step a3"><div class="flow-order">REFINE</div><div class="flow-name">Pipelines declared in SQL</div><div class="flow-desc">Dynamic tables keep clicks, sales, and Customer 360 current - hourly all year, minutes for the event.</div></div>
        <div class="flow-connector a3">&rarr;</div>
        <div class="flow-step a4"><div class="flow-order">SERVE</div><div class="flow-name">Compute that follows demand</div><div class="flow-desc">BI on its own warehouse, scaling 1 to 3 clusters; pipelines isolated on another.</div></div>
        <div class="flow-connector a4">&rarr;</div>
        <div class="flow-step a5"><div class="flow-order">USE</div><div class="flow-name">Power BI, apps, and AI</div><div class="flow-desc">One set of masking and row rules applies to every tool, including natural-language questions.</div></div>
      </div>
      <div class="punch a5">Marts become views and the batch window becomes a setting - <span class="accent">one copy of the truth</span>.</div>
    </div>
  </section>""")

slides.append("""
  <section class="slide" id="s5">
    <div class="content-slide">
      <h2 class="slide-title a1">See Black Friday <span class="accent">As It Lands</span></h2>
      <p class="slide-subtitle a1">Raw web and app events, queried with SQL the analysts already know - including a late vendor file with a field nobody planned for.</p>
      <div class="stat-band three a2">
        <div><div class="stat-num">4.7M</div><div class="stat-label">raw JSON events from about 960,000 shopping sessions, queried in place</div></div>
        <div><div class="stat-num">19x</div><div class="stat-label">peak-hour traffic on Black Friday - about 46,000 events vs 2,400 on a normal hour</div></div>
        <div><div class="stat-num">1 in 3</div><div class="stat-label">mobile checkouts hit a payment error at the 2 AM peak - about 4,800 lost that week</div></div>
      </div>
      <div class="verb-row">
        <div class="verb a3"><b>Clicks join orders:</b> every purchase event carries its order number, so a failed checkout becomes a lost-revenue number, not a hunch.</div>
        <div class="verb a4"><b>A late vendor file</b> with a field nobody planned for loads in one statement and is queryable immediately - no schema change, no ticket.</div>
      </div>
      <div class="punch a5">Your clickstream stops being an engineering project and becomes <span class="accent">a question anyone can ask</span>.</div>
    </div>
  </section>""")

slides.append("""
  <section class="slide" id="s6">
    <div class="content-slide">
      <h2 class="slide-title a1">Live Numbers, <span class="accent">Not Last Night's</span></h2>
      <p class="slide-subtitle a1">Choose freshness per business moment - and pay for peak freshness only on peak days.</p>
      <div class="stat-band three a2">
        <div><div class="stat-num">10 s</div><div class="stat-label">war-room view: orders landing, refreshed every ten seconds</div></div>
        <div><div class="stat-num">1 min</div><div class="stat-label">full analytics pipeline in peak mode - one line to switch on for the weekend</div></div>
        <div><div class="stat-num">1 hr</div><div class="stat-label">the rest of the year - one line to switch back on Tuesday</div></div>
      </div>
      <div class="verb-row">
        <div class="verb a3"><b>No re-engineering:</b> the same pipeline runs at a different freshness. No new cluster, no new tool.</div>
        <div class="verb a4"><b>Decisions at 2 AM</b> are made on what is selling right now, not on a batch that ran before the doors opened.</div>
      </div>
      <div class="punch a5">Freshness becomes a business decision per weekend, <span class="accent">not an architecture project</span>.</div>
    </div>
  </section>""")

slides.append("""
  <section class="slide" id="s7">
    <div class="content-slide">
      <h2 class="slide-title a1">The Peak <span class="accent">Doesn't Knock It Over</span></h2>
      <p class="slide-subtitle a1">32 analysts hitting the Black Friday dashboards at once, on the smallest warehouse size.</p>
      <div class="stat-band a2">
        <div><div class="stat-num">1 &rarr; 3</div><div class="stat-label">clusters, added automatically and released when the rush ends</div></div>
        <div><div class="stat-num">~50/s</div><div class="stat-label">queries answered - about 3,000 in one minute</div></div>
        <div><div class="stat-num">0</div><div class="stat-label">errors and zero queued queries during the burst</div></div>
        <div><div class="stat-num">414 ms</div><div class="stat-label">median response; 846 ms at the 95th percentile</div></div>
      </div>
      <div class="verb-row">
        <div class="verb a3"><b>Pipelines run on their own warehouse,</b> so the analysts' rush and the data loads never compete.</div>
        <div class="verb a4"><b>A hard credit limit</b> on the warehouses means peak capacity cannot turn into a runaway bill. Billing is per second.</div>
      </div>
      <p class="note a5">Measured in the demo on synthetic data. The POC is where this is proven at UNIQUE's volumes.</p>
      <div class="punch a5">Size for an average night and <span class="accent">still win the busiest one</span>.</div>
    </div>
  </section>""")

slides.append("""
  <section class="slide" id="s8">
    <div class="content-slide">
      <h2 class="slide-title a1">Did the Promotions Pay? <span class="accent">Known on Monday</span></h2>
      <p class="slide-subtitle a1">Black Friday week 2026: $21.8M revenue, up 41% on 2025. One governed answer for marketing and finance.</p>
      <div class="use-table a2">
        <div class="ut-head">Campaign</div><div class="ut-head">Avg discount</div><div class="ut-head">Gross margin</div><div class="ut-head">What it bought</div>
        <div class="ut-cell name">Doorbusters<span>Black Friday to Sunday</span></div><div class="ut-cell">50%</div><div class="ut-cell">10%</div><div class="ut-cell">Volume - most revenue, least margin per dollar</div>
        <div class="ut-cell name">Cyber Monday<span>Online deals</span></div><div class="ut-cell">33%</div><div class="ut-cell">33%</div><div class="ut-cell">Balanced volume and margin</div>
        <div class="ut-cell name">Early access<span>Loyalty, Thanksgiving</span></div><div class="ut-cell">20%</div><div class="ut-cell">44%</div><div class="ut-cell">Margin - from the customers who come anyway</div>
        <div class="ut-cell name">Full price<span>Regular trading</span></div><div class="ut-cell">5%</div><div class="ut-cell">53%</div><div class="ut-cell">The baseline</div>
      </div>
      <div class="punch a5">Safe to hand to 500 people: emails masked for marketing, <span class="accent">Europe sees only Europe</span> - in every tool.</div>
    </div>
  </section>""")

slides.append("""
  <section class="slide" id="s9">
    <div class="content-slide">
      <h2 class="slide-title a1">Prove It on <span class="accent">Your Black Friday</span></h2>
      <p class="slide-subtitle a1">A POC with Accenture that replays last year's Black Friday week, against success criteria we write together.</p>
      <div class="flow">
        <div class="flow-step lead a2"><div class="flow-order">STEP 1</div><div class="flow-name">Replay the week</div><div class="flow-desc">Load last year's Black Friday orders and clickstream from your Azure region, including the Netezza history.</div></div>
        <div class="flow-connector a2">&rarr;</div>
        <div class="flow-step a3"><div class="flow-order">STEP 2</div><div class="flow-name">Repoint Power BI</div><div class="flow-desc">Your existing reports on Snowflake, so users judge it with the tool they already use.</div></div>
        <div class="flow-connector a3">&rarr;</div>
        <div class="flow-step a4"><div class="flow-order">STEP 3</div><div class="flow-name">Run the 2 AM peak</div><div class="flow-desc">500 concurrent users at peak-hour volume, with freshness in minutes.</div></div>
        <div class="flow-connector a4">&rarr;</div>
        <div class="flow-step a5"><div class="flow-order">STEP 4</div><div class="flow-name">Security review</div><div class="flow-desc">Masking, row access, and audit validated by your security team before go-live.</div></div>
      </div>
      <div class="verb-row">
        <div class="verb a5"><b>What you leave with:</b> measured results on your own data, a sizing estimate for next November, and a migration plan for the Netezza and SQL Server workloads.</div>
      </div>
      <div class="punch a5">Success is written by you: for example, <span class="accent">peak-hour dashboards under X seconds</span> for 500 users.</div>
    </div>
  </section>""")

slides.append("""
  <section class="slide" id="s10">
    <div class="content-slide">
      <h2 class="slide-title a1">Three Things to <span class="accent">Remember</span></h2>
      <p class="slide-subtitle a1">If nothing else sticks from today, these should.</p>
      <div class="grid-3">
        <div class="card a2"><div class="card-tag">The peak</div><div class="card-name">"Capacity follows the rush, then lets go."</div><div class="card-desc">Clusters grow with Black Friday demand and shrink after it, billed per second and capped by a hard credit limit.</div></div>
        <div class="card a3"><div class="card-tag">The numbers</div><div class="card-name">"Decide at 2 AM on live data."</div><div class="card-desc">Seconds for the war room, minutes for the full pipeline on event weekends, hourly the rest of the year.</div></div>
        <div class="card a4"><div class="card-tag">The outcome</div><div class="card-name">"Know on Monday what paid."</div><div class="card-desc">One governed answer on promotion margin, safe to share with 500 people and the AI assistant alike.</div></div>
      </div>
      <div class="verb-row">
        <div class="verb a5"><b>Our question for you:</b> what would you need to see on your own Black Friday week to be confident before next November?</div>
      </div>
      <div class="punch a5">Black Friday becomes a busy night, <span class="accent">not an IT risk</span>.</div>
      <p class="note a5">Next step: agree POC scope and success criteria with Accenture, then schedule the replay of last year's Black Friday week.</p>
    </div>
  </section>""")

n = len(slides)
dots = '\n'.join(f'  <button class="dot{" active" if i == 0 else ""}" data-index="{i}" aria-label="Slide {i+1}"></button>' for i in range(n))
tail = re.sub(r'<div class="dots" id="dots">.*?</div>', f'<div class="dots" id="dots">\n{dots}\n</div>', tail, count=1, flags=re.S)
tail = tail.replace('<span id="slide-num">1</span> / 9', f'<span id="slide-num">1</span> / {n}')

html = head + extra_css + '  </style>\n</head>\n<body>\n<div class="deck" id="deck">\n' + '\n'.join(slides) + '\n\n</div>\n\n' + tail

# Proportional sizing (fit-check.md "Fixing non-proportional sizing"): re-express every
# clamp(min, Nvw|Nvh, max) as the value it renders at 1440x810, scaled by min(vw, vh).
def to_px(v):
    v = v.strip()
    if v.endswith('rem'): return float(v[:-3]) * 16
    if v.endswith('px'): return float(v[:-2])
    if v.endswith('vw'): return float(v[:-2]) * 14.4
    if v.endswith('vh'): return float(v[:-2]) * 8.1
    raise ValueError(v)

def prop(m):
    lo, mid, hi = (p.strip() for p in m.group(1).split(','))
    try:
        at = min(max(to_px(lo), to_px(mid)), to_px(hi))
    except ValueError:
        return m.group(0)
    return f'clamp({lo}, min({at/14.4:.3f}vw, {at/8.1:.3f}vh), {at*4:.0f}px)'

style_end = html.index('</style>')
css = re.sub(r'clamp\(([^()]*)\)', prop, html[:style_end])
html = css + html[style_end:]

# Scale content slides up to fill the frame (layout computed at the smaller box)
SCALE = {'s2': 1.18, 's3': 1.2, 's4': 1.2, 's5': 1.2, 's6': 1.2, 's7': 1.2, 's8': 1.1, 's9': 1.2, 's10': 1.2}
scale_css = ''.join(f'#{k} .content-slide {{ width: calc(100% / {v}); height: calc(100% / {v}); transform: scale({v}); transform-origin: top left; }}\n'
                    for k, v in SCALE.items())
html = html.replace('</style>', scale_css + '@media (max-width: 900px) { .content-slide { transform: none !important; width: 100% !important; height: 100% !important; } }\n</style>', 1)
assert html.count('<div') == html.count('</div>'), (html.count('<div'), html.count('</div>'))
assert len(re.findall(r'class="dot( active)?"', html)) == n
open('index.html', 'w').write(html)
print('slides', n, 'bytes', len(html))
