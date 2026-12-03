with open("backend/modules/opportunities/scoring/narratives.py", "r", encoding="utf-8") as f:
    c = f.read()

# Fix _narrate_adx to handle any format
old = '''def _narrate_adx(a3):
    n = float(_extract_number(a3.rationale))
    if n >= 40: return "趋势非常强劲，顺势交易有利。"
    if n >= 25: return "处于有效趋势区间，方向性交易可行。"
    if n >= 20: return "趋势弱，需关注是否转为震荡市场。"
    return "趋势不明显，可能处于震荡市场，建议观望。"'''

new = '''def _narrate_adx(a3):
    try:
        n = float(_extract_number(a3.rationale))
    except (ValueError, IndexError):
        return "趋势判断数据异常。"
    if n >= 40: return "趋势非常强劲，顺势交易有利。"
    if n >= 25: return "处于有效趋势区间，方向性交易可行。"
    if n >= 20: return "趋势弱，需关注是否转为震荡市场。"
    return "趋势不明显，可能处于震荡市场，建议观望。"'''

c = c.replace(old, new)
with open("backend/modules/opportunities/scoring/narratives.py", "w", encoding="utf-8", newline="") as f:
    f.write(c)
print("Fixed")
