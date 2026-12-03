import { TPBar } from "./TPBar"
import type { TradeLevels } from "../../shared/types"

// v10.1: Delegates to TPBar for backward compatibility
export function TradePanel({ tl }: { tl: TradeLevels }) {
  return <TPBar tl={tl} large />
}
