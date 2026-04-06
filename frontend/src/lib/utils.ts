import { type ClassValue, clsx } from "clsx";

export function cn(...inputs: ClassValue[]) {
  return clsx(inputs);
}

/** BTCUSDT → BTC/USDT */
export function formatSymbol(symbol: string): string {
  if (symbol.endsWith("USDT")) return symbol.slice(0, -4) + "/USDT";
  if (symbol.endsWith("BTC")) return symbol.slice(0, -3) + "/BTC";
  if (symbol.endsWith("ETH")) return symbol.slice(0, -3) + "/ETH";
  if (symbol.endsWith("BNB")) return symbol.slice(0, -3) + "/BNB";
  return symbol;
}

export function formatPrice(price: number): string {
  if (price >= 1000) return price.toLocaleString("en-US", { maximumFractionDigits: 2 });
  if (price >= 1) return price.toFixed(4);
  return price.toFixed(6);
}

export function formatPercent(v: number): string {
  return `${(v * 100).toFixed(0)}%`;
}

export const LINE_COLORS: Record<string, string> = {
  support: "#22c55e",
  resistance: "#ef4444",
  trendline_up: "#3b82f6",
  trendline_down: "#3b82f6",
  channel_up: "#60a5fa",
  channel_down: "#60a5fa",
  fib_retracement: "#eab308",
  fib_extension: "#f59e0b",
};

export const PATTERN_COLORS: Record<string, string> = {
  head_shoulders: "#a855f7",
  head_shoulders_inv: "#a855f7",
  double_top: "#ec4899",
  double_bottom: "#ec4899",
  triangle_sym: "#06b6d4",
  triangle_asc: "#06b6d4",
  triangle_desc: "#06b6d4",
  wedge_up: "#f97316",
  wedge_down: "#f97316",
};

export const LINE_TYPE_LABELS: Record<string, string> = {
  support: "支撑线",
  resistance: "阻力线",
  trendline_up: "上升趋势线",
  trendline_down: "下降趋势线",
  channel_up: "上升通道",
  channel_down: "下降通道",
  fib_retracement: "斐波那契回撤",
  fib_extension: "斐波那契扩展",
};

export const PATTERN_TYPE_LABELS: Record<string, string> = {
  head_shoulders: "头肩顶",
  head_shoulders_inv: "头肩底",
  double_top: "双顶",
  double_bottom: "双底",
  triangle_asc: "上升三角",
  triangle_desc: "下降三角",
  triangle_sym: "对称三角",
  wedge_up: "上升楔形",
  wedge_down: "下降楔形",
  flag_bull: "牛旗",
  flag_bear: "熊旗",
};

export const TIMEFRAMES = ["1m", "5m", "15m", "30m", "1h", "4h", "1d"];

// ── 自动解释生成 ──────────────────────────────────────────────────────────

import type { DetectedLine, DetectedPattern } from "@/lib/api";

export function generateLineExplanation(line: DetectedLine): string {
  const price = (line.params as { price?: number })?.price;
  const touches = line.points.length;
  const strength = Math.round(line.strength * 100);

  switch (line.line_type) {
    case "support": {
      const level = price ? `${formatPrice(price)}` : "该价位";
      const quality = strength >= 70 ? "强支撑" : strength >= 40 ? "中等支撑" : "弱支撑";
      return `价格在 ${level} 附近经过 ${touches} 次触及后获得支撑，属${quality}（强度 ${strength}%）。若价格回踩此位止跌企稳，可视为做多参考；若有效跌破则趋势反转信号增强。`;
    }
    case "resistance": {
      const level = price ? `${formatPrice(price)}` : "该价位";
      const quality = strength >= 70 ? "强阻力" : strength >= 40 ? "中等阻力" : "弱阻力";
      return `价格在 ${level} 附近经过 ${touches} 次触及后受阻回落，属${quality}（强度 ${strength}%）。价格若多次尝试突破未果，做多需谨慎；若成交量放大突破则可能开启新行情。`;
    }
    case "trendline_up": {
      const quality = strength >= 70 ? "强势" : strength >= 40 ? "稳定" : "初步形成的";
      return `上升趋势线由 ${touches} 个低点连接而成，${quality}多头结构（强度 ${strength}%）。价格沿此线逐步抬升，回踩趋势线附近是潜在买入机会；若有效跌破，趋势可能转弱。`;
    }
    case "trendline_down": {
      const quality = strength >= 70 ? "强势" : strength >= 40 ? "稳定" : "初步形成的";
      return `下降趋势线由 ${touches} 个高点连接而成，${quality}空头结构（强度 ${strength}%）。价格受此压制持续走低，反弹至趋势线附近是潜在卖出机会；若有效向上突破，趋势可能转强。`;
    }
    case "channel_up": {
      return `上升通道由平行的支撑线与压力线构成，强度 ${strength}%。价格在两线之间震荡上行，下轨附近可考虑买入，上轨附近可考虑减仓或止盈；突破上轨可能加速上涨，跌破下轨需警惕趋势反转。`;
    }
    case "channel_down": {
      return `下降通道由平行的压力线与支撑线构成，强度 ${strength}%。价格在两线之间震荡下行，上轨附近可考虑卖出，下轨附近可考虑短暂止跌；突破上轨是趋势反转信号，跌破下轨则跌势可能加速。`;
    }
    case "fib_retracement": {
      const params = line.params as Record<string, unknown>;
      const dir = params.direction === "up" ? "上涨" : "下跌";
      const key = params.retracement as Record<string, number> | undefined;
      const r618 = key?.["0.618"] ? formatPrice(key["0.618"]) : null;
      const r382 = key?.["0.382"] ? formatPrice(key["0.382"]) : null;
      let extra = "";
      if (r382 && r618) extra = `关键回撤位：0.382 对应 ${r382}，0.618 对应 ${r618}。`;
      return `基于最近一段显著${dir}波段绘制的斐波那契回撤。${extra}0.382 和 0.618 是最常见的支撑/阻力区间，价格在这些位置止跌或止涨的概率较高，可结合成交量和其他信号判断方向。`;
    }
    case "fib_extension": {
      const params = line.params as Record<string, unknown>;
      const dir = params.direction === "up" ? "上涨" : "下跌";
      const key = params.extension as Record<string, number> | undefined;
      const e618 = key?.["1.618"] ? formatPrice(key["1.618"]) : null;
      let extra = "";
      if (e618) extra = `1.618 扩展目标位为 ${e618}。`;
      return `基于波段幅度计算的斐波那契扩展目标，用于预测${dir}行情延伸的潜在目标区。${extra}1.272 和 1.618 是最常参考的目标位，可用于设置止盈或预判阻力/支撑。`;
    }
    default:
      return "";
  }
}

export function generatePatternExplanation(pattern: DetectedPattern): string {
  const conf = Math.round(pattern.confidence * 100);
  const target = pattern.target_price ? `目标价 ${formatPrice(pattern.target_price)}` : null;
  const quality = conf >= 75 ? "高置信度" : conf >= 55 ? "中等置信度" : "低置信度，需谨慎参考";

  switch (pattern.pattern_type) {
    case "head_shoulders":
      return `头肩顶是经典顶部反转形态，由左肩、头部（最高点）、右肩组成，左右肩高度相近。当前置信度 ${conf}%（${quality}）。颈线被有效跌破后为看跌信号${target ? `，量度目标为${target}` : ""}。等待颈线附近放量下跌或回踩颈线压力后介入做空更稳妥。`;
    case "head_shoulders_inv":
      return `头肩底是经典底部反转形态，由左肩、头部（最低点）、右肩组成。当前置信度 ${conf}%（${quality}）。颈线被有效突破后为看涨信号${target ? `，量度目标为${target}` : ""}。突破后放量确认或回踩颈线获得支撑时可考虑做多。`;
    case "double_top":
      return `双顶形态由两个接近等高的顶部构成，中间经历明显回调。置信度 ${conf}%（${quality}），属看跌反转信号。颈线（两顶间低点）跌破后确认形态成立${target ? `，目标价 ${target}` : ""}。建议等待跌破颈线并确认有效后操作。`;
    case "double_bottom":
      return `双底形态由两个接近等低的底部构成，中间经历明显反弹。置信度 ${conf}%（${quality}），属看涨反转信号。颈线（两底间高点）突破后确认形态成立${target ? `，目标价 ${target}` : ""}。突破颈线放量为更强的做多信号。`;
    case "triangle_asc":
      return `上升三角形由水平上轨压力和不断抬升的下轨支撑组成，多头逐渐积累。置信度 ${conf}%（${quality}）。通常是趋势延续的看涨形态，上轨有效突破后可能加速上行${target ? `，目标价 ${target}` : ""}。突破时成交量放大为可靠信号。`;
    case "triangle_desc":
      return `下降三角形由水平下轨支撑和不断下移的上轨压力组成，空头逐渐主导。置信度 ${conf}%（${quality}）。通常是趋势延续的看跌形态，下轨有效跌破后可能加速下行${target ? `，目标价 ${target}` : ""}。跌破时成交量放大信号更可靠。`;
    case "triangle_sym":
      return `对称三角形由高点递降和低点递升的两条收敛线构成，多空力量均衡。置信度 ${conf}%（${quality}）。方向不确定，需等待突破方向确认：向上突破延续涨势，向下突破延续跌势${target ? `，预计目标幅度参考 ${target}` : ""}。突破前避免仓位过重。`;
    case "wedge_up":
      return `上升楔形两边均向上倾斜但逐渐收敛，上涨动能减弱，通常为看跌信号。置信度 ${conf}%（${quality}）。下轨跌破后多转为下跌${target ? `，目标价 ${target}` : ""}。常出现在上涨末期或反弹段，需警惕假突破。`;
    case "wedge_down":
      return `下降楔形两边均向下倾斜但逐渐收敛，下跌动能减弱，通常为看涨信号。置信度 ${conf}%（${quality}）。上轨有效突破后多转为上涨${target ? `，目标价 ${target}` : ""}。常出现在下跌末期，可关注突破后的量能配合。`;
    case "flag_bull":
      return `牛旗形态由急速上涨（旗杆）后的小幅整理通道构成，是强势上涨后的短暂休整。置信度 ${conf}%（${quality}）。整理通道上轨突破为做多信号，目标幅度通常等于旗杆高度${target ? `（约 ${target}）` : ""}。`;
    case "flag_bear":
      return `熊旗形态由急速下跌（旗杆）后的小幅反弹通道构成，是强势下跌后的短暂反弹。置信度 ${conf}%（${quality}）。反弹通道下轨跌破为做空信号，目标幅度通常等于旗杆高度${target ? `（约 ${target}）` : ""}。`;
    default:
      return "";
  }
}
