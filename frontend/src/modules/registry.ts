import type { ModuleSpec } from "../shared/types"
import { HomeModule } from "./home"
import { NewsModule } from "./news"
import { OpportunitiesModule } from "./opportunities"

export const MODULES: ModuleSpec[] = [
  { id: "home",           name: "\u9996\u9875",     icon: "Home",        component: HomeModule,           order: 1 },
  { id: "news",           name: "\u5E02\u573A\u65B0\u95FB", icon: "Newspaper",   component: NewsModule,           order: 2 },
  { id: "opportunities",  name: "\u4EA4\u6613\u673A\u4F1A", icon: "TrendingUp",  component: OpportunitiesModule,  order: 3 },
]
