import { useQuery } from "@tanstack/react-query"
import { healthApi } from "@/lib/api"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Activity, RefreshCw, Circle } from "lucide-react"

export function Header() {
  const { data: health, isLoading, refetch } = useQuery({
    queryKey: ["health"],
    queryFn: healthApi.check,
    refetchInterval: 30000, // Check every 30 seconds
  })

  const getStatusColor = (status?: string) => {
    if (!status) return "bg-gray-400"
    return status === "healthy" ? "bg-green-500" : "bg-yellow-500"
  }

  return (
    <header className="flex h-16 items-center justify-between border-b bg-background px-6">
      <div className="flex items-center gap-4">
        <h1 className="text-lg font-semibold">RAG Experimentation Platform</h1>
      </div>

      <div className="flex items-center gap-4">
        {/* Health Status */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" size="sm" className="gap-2">
              <Circle
                className={`h-2 w-2 fill-current ${
                  isLoading
                    ? "text-gray-400"
                    : health?.status === "healthy"
                    ? "text-green-500"
                    : "text-yellow-500"
                }`}
              />
              <span className="hidden sm:inline">
                {isLoading ? "Checking..." : health?.status || "Unknown"}
              </span>
              <Activity className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel className="flex items-center justify-between">
              System Health
              <Button
                variant="ghost"
                size="icon"
                className="h-6 w-6"
                onClick={() => refetch()}
              >
                <RefreshCw className="h-3 w-3" />
              </Button>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            {health?.services &&
              Object.entries(health.services).map(([service, status]) => (
                <DropdownMenuItem key={service} className="justify-between">
                  <span className="capitalize">{service}</span>
                  <Badge
                    variant={status === "healthy" ? "success" : "warning"}
                    className="text-xs"
                  >
                    {status}
                  </Badge>
                </DropdownMenuItem>
              ))}
            {!health?.services && (
              <DropdownMenuItem disabled>
                No service data available
              </DropdownMenuItem>
            )}
            <DropdownMenuSeparator />
            <DropdownMenuItem disabled className="text-xs text-muted-foreground">
              Version: {health?.version || "Unknown"}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  )
}
