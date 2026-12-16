from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

NAVY = RGBColor(0x1B, 0x2A, 0x41)
BLUE = RGBColor(0x29, 0x5F, 0xA6)
GREY = RGBColor(0x55, 0x5F, 0x6D)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, lines, size=18, color=NAVY, bold=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size = Pt(size)
        p.font.color.rgb = color
        p.font.bold = bold
        p.space_after = Pt(8)
    return box


def slide(title, subtitle=None):
    s = prs.slides.add_slide(BLANK)
    text(s, 0.6, 0.4, 12, 0.9, [title], size=32, bold=True)
    if subtitle:
        text(s, 0.6, 1.15, 12, 0.6, [subtitle], size=16, color=GREY)
    return s


def card(s, x, y, w, h, heading, body):
    shape = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(0xEE, 0xF3, 0xF9)
    shape.line.color.rgb = BLUE
    text(s, x + 0.2, y + 0.15, w - 0.4, 0.6, [heading], size=18, color=BLUE, bold=True)
    text(s, x + 0.2, y + 0.75, w - 0.4, h - 0.9, body, size=14)


# 1. Value map
s = slide("Value map: three business goals, one platform",
          "Mapped to what Leo and Alex said matters: growth, margin, and risk")
card(s, 0.6, 2.0, 3.9, 4.6, "Revenue growth",
     ["One customer view across channels", "Personalized campaigns and win-back",
      "Self-service analytics for 500 users", "Hourly data instead of overnight batch"])
card(s, 4.7, 2.0, 3.9, 4.6, "Cost and margin",
     ["Retire Netezza capacity constraints", "Retire SQL Server marts as views",
      "Pay for compute only when running", "Separate ETL and BI workloads"])
card(s, 8.8, 2.0, 3.9, 4.6, "Risk and resilience",
     ["Masked PII and role-based access", "Regional row-level access by design",
      "Time Travel and clones for recovery", "Data quality checks on pipelines"])

# 2. POC summary
s = slide("POC summary: what Accenture and UNIQUE validated",
          "Example results from the boot camp reference set; confirm against the actual UNIQUE POC before presenting")
text(s, 0.6, 2.0, 12, 4.5, [
    "- About 5x faster than Netezza on average",
    "- Overnight batch projected at 4.5 hours, down from 6, with larger data volume",
    "- Hourly ingest validated in place of batch",
    "- Consistent performance under heavy concurrent query load",
    "- Power BI queries about 6.2x faster on average; reports repointed to Snowflake",
    "- JSON clickstream data usable by analysts",
    "- LiveRamp and Bond Brand Loyalty data integrated via Marketplace",
    "- Python transformations ran through Snowpark",
], size=20)

# 3. Customer story
s = slide("Customer story: [retail reference to be confirmed]",
          "Placeholder: pick a retail reference from Compass or Glean before the session")
text(s, 0.6, 2.0, 12, 4.5, [
    "Situation: [their starting point, in the customer's own words]",
    "Challenge: [the outcome they were trying to fix]",
    "What they did: [workloads moved and the sequence]",
    "Result: [metric with a source you can cite]",
    "Why it matters to UNIQUE: [link to Next Retail personalization]",
], size=20)

# 4. Pricing
s = slide("High-level pricing: sizing in progress",
          "Do not present a number until the sizing run is complete")
text(s, 0.6, 2.0, 12, 4.5, [
    "Method: jp-sizing or Credit Blizzard, from the completed sizing questionnaire",
    "Scenarios: Basic, Moderate, Aggressive, with ramp-up and data growth",
    "Inputs: Netezza size and users, 500 BI users at peak concurrency, clickstream volume per day, hourly refresh, AI usage",
    "Output: annual Snowflake credit estimate per scenario, with rate-card source cited",
    "Edition: Business Critical; confirm UNIQUE's target cloud and region (Azure East-US-2 today)",
    "Framing: pricing follows value; show Basic and Moderate, keep Aggressive for planning",
], size=20)

# 5. Next steps
s = slide("Next steps: from discovery to a proof of concept",
          "Mutual Success Plan, shared with UNIQUE")
text(s, 0.6, 2.0, 12, 4.5, [
    "1. Confirm the value map and priorities with Alex and Leo",
    "2. Scope the POC with Accenture: Netezza workload sample, Power BI repoint, clickstream",
    "3. Agree success criteria with UNIQUE's data architecture team",
    "4. Complete security review for PII and regional access",
    "5. Return with the commercial proposal and sizing",
], size=20)

prs.save("/Users/jvo/.snowflake/cortex/playground/workspace/unique_demo/UNIQUE_Executive_Readout.pptx")
print("saved", len(prs.slides), "slides")
