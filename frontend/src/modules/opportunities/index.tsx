import type { ModuleProps } from "../../shared/types"
import { PickList } from "./PickList"

export function OpportunitiesModule({ report }: ModuleProps) {
  return (
    <div>
      <div className="section-header">
        <span className="section-dot amber" />
        <span className="section-label">{"交易机会"}</span>
      </div>
      <PickList picks={report.picks} />
    </div>
  )
}
