export const TXT: [string,string][] = [
  ["structure+EMA bullish","\u7ED3\u6784+\u5747\u7EBF\u5171\u632F\u505A\u591A"],["structure+EMA bearish","\u7ED3\u6784+\u5747\u7EBF\u5171\u632F\u505A\u7A7A"],
  ["structure bullish","\u5E02\u573A\u7ED3\u6784\u505A\u591A"],["structure bearish","\u5E02\u573A\u7ED3\u6784\u505A\u7A7A"],
  ["EMA bullish","\u5747\u7EBF\u6392\u5217\u505A\u591A"],["EMA bearish","\u5747\u7EBF\u6392\u5217\u505A\u7A7A"],
  ["L2 div+momentum","\u4E8C\u7EA7\u80CC\u79BB+\u52A8\u91CF\u914D\u5408"],["L1 div+momentum","\u4E00\u7EA7\u80CC\u79BB+\u52A8\u91CF\u914D\u5408"],["L1 div(no momentum)","\u4E00\u7EA7\u80CC\u79BB(\u7B49\u52A8\u91CF)"],
  ["divergence confirmed","\u80CC\u79BB\u786E\u8BA4"],["extreme signal","\u6781\u7AEF\u503C\u4FE1\u53F7"],["short-term momentum reverse","\u77ED\u671F\u52A8\u91CF\u53CD\u5411"],
  ["extreme trend","\u6781\u5F3A\u8D8B\u52BF"],["strong trend","\u5F3A\u8D8B\u52BF"],["clear trend","\u8D8B\u52BF\u660E\u786E"],
  ["valid trend","\u8D8B\u52BF\u6709\u6548"],["weak trend","\u5F31\u8D8B\u52BF"],["unclear trend","\u8D8B\u52BF\u6A21\u7CCA"],
  ["extreme vol","\u6781\u7AEF\u653E\u91CF"],["normal vol","\u6B63\u5E38\u6CE2\u52A8"],["low vol","\u4F4E\u6CE2\u52A8"],["high vol","\u9AD8\u6CE2\u52A8"],
  ["no S/R data","\u65E0\u652F\u963B\u6570\u636E"],["no S/R detected","\u672A\u68C0\u6D4B\u5230\u652F\u963B"],["not major coin","\u975E\u4E3B\u6D41\u5E01\u79CD"],["no vol data","\u65E0\u91CF\u6570\u636E"],
  ["no funding data","\u65E0\u8D39\u7387\u6570\u636E"],["no price","\u65E0\u4EF7\u683C"],["insufficient data","\u6570\u636E\u4E0D\u8DB3"],
  ["no direction","\u65B9\u5411\u4E0D\u660E\u786E"],["not aligned","\u65B9\u5411\u76F8\u53CD"],["aligned","\u65B9\u5411\u4E00\u81F4"],
  ["deep oversold","\u6DF1\u5EA6\u8D85\u5356"],["deep overbought","\u6DF1\u5EA6\u8D85\u4E70"],["slight oversold","\u504F\u5356"],["slight overbought","\u504F\u4E70"],
  ["strong reverse","\u5F3A\u53CD\u5411"],["no divergence","\u65E0\u80CC\u79BB"],["none","\u65E0"],
  ["3TF+2","\u4E09\u5468\u671F\u5171\u632F+2"],["2TF+1","\u53CC\u5468\u671F\u5171\u632F+1"],["3-cycle resonance","\u4E09\u5468\u671F\u5171\u632F"],["2-cycle resonance","\u53CC\u5468\u671F\u5171\u632F"],
  ["bullish","\u591A\u5934"],["bearish","\u7A7A\u5934"],["neutral","\u4E2D\u6027"],
  ["excellent","\u4F18\u79C0"],["good","\u826F\u597D"],["fair","\u8FBE\u6807"],["below avg","\u504F\u4F4E"],["marginal","\u52C9\u5F3A"],["minimum","\u4E34\u754C"],
  ["excluded","\u6392\u9664"],["crowded","\u504F\u62E5\u6324"],["normal","\u6B63\u5E38"],["ranging","\u6A2A\u76D8\u9707\u8361"],
  ["oversold","\u8D85\u5356"],["overbought","\u8D85\u4E70"],["deepOS","\u6DF1\u5EA6\u8D85\u5356"],["OS","\u8D85\u5356"],["slightOS","\u504F\u5356"],
  ["deepOB","\u6DF1\u5EA6\u8D85\u4E70"],["OB","\u8D85\u4E70"],["slightOB","\u504F\u4E70"],
  ["strong","\u5F3A"],["weak","\u5F31"],["flat","\u5E73"],["reverse","\u53CD\u5411"],
  ["dist","\u8DDD\u79BB"],["too far","\u8FC7\u8FDC"],["far","\u8FDC"],["ok","\u5C1A\u53EF"],["no data","\u65E0\u6570\u636E"],
  ["struct:","\u7ED3\u6784: "],["EMA order:","\u5747\u7EBF\u6392\u5E8F: "],
  ["R:R","\u76C8\u4E8F\u6BD4"],["S/R","\u652F\u6491\u963B\u529B"],["ADX","\u8D8B\u52BF\u5F3A\u5EA6"],
  ["momentum","RSI\u52A8\u91CF"],["extreme RSI","\u8D85\u4E70\u8D85\u5356"],["divergence","\u80CC\u79BB"],
  ["volatility","\u6CE2\u52A8\u7387"],["volume","\u6210\u4EA4\u91CF"],["funding","\u8D44\u91D1\u8D39\u7387"],
  ["struct+EMA","\u7ED3\u6784+\u5747\u7EBF"],["touches","\u6B21\u89E6\u53CA"],
]

export function translateCN(text:string):string {
  let t = text; for (const [en,cn] of TXT) { t = t.replace(new RegExp(en.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"),"g"), cn) }; return t
}
