import { NavLink } from "react-router-dom"
import { cn } from "@/lib/utils"
import {
  Database,
  Settings,
  Layers,
  MessageSquare,
  BarChart3,
  Activity,
  LayoutDashboard,
  FileText,
} from "lucide-react"
import { ScrollArea } from "@/components/ui/scroll-area"

const navigation = [
  { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { name: "Datasets", href: "/datasets", icon: Database },
  { name: "Configurations", href: "/configs", icon: Settings },
  { name: "Indexes", href: "/indexes", icon: Layers },
  { name: "Chat", href: "/chat", icon: MessageSquare },
  { name: "Evaluations", href: "/evaluations", icon: BarChart3 },
  { name: "Jobs", href: "/jobs", icon: Activity },
]

export function Sidebar() {
  return (
    <div className="flex h-full w-64 flex-col border-r bg-background">
      {/* Logo */}
      <div className="flex h-16 items-center border-b px-6">
        <FileText className="h-6 w-6 text-primary" />
        <span className="ml-2 text-lg font-semibold">RAG Platform</span>
      </div>

      {/* Navigation */}
      <ScrollArea className="flex-1 px-3 py-4">
        <nav className="space-y-1">
          {navigation.map((item) => (
            <NavLink
              key={item.name}
              to={item.href}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                )
              }
            >
              <item.icon className="h-5 w-5" />
              {item.name}
            </NavLink>
          ))}
        </nav>
      </ScrollArea>

      {/* Footer */}
      <div className="border-t p-4">
        <p className="text-xs text-muted-foreground">
          RAG Experimentation Platform
        </p>
        <p className="text-xs text-muted-foreground">v0.1.0</p>
      </div>
    </div>
  )
}
