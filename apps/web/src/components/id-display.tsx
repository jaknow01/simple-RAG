import { useState } from "react"
import { Copy, Check } from "lucide-react"
import { Button } from "@/components/ui/button"
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import { cn } from "@/lib/utils"

interface IdDisplayProps {
  id: string
  className?: string
  truncateLength?: number
}

export function IdDisplay({ id, className, truncateLength = 8 }: IdDisplayProps) {
  const [copied, setCopied] = useState(false)

  const handleCopy = async () => {
    await navigator.clipboard.writeText(id)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const displayId = id.length > truncateLength ? `${id.slice(0, truncateLength)}...` : id

  return (
    <div className={cn("flex items-center gap-1 font-mono text-xs", className)}>
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <code className="rounded bg-muted px-1.5 py-0.5 text-muted-foreground cursor-default">
              {displayId}
            </code>
          </TooltipTrigger>
          <TooltipContent>
            <p className="font-mono text-xs">{id}</p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
      <Button
        variant="ghost"
        size="icon"
        className="h-6 w-6"
        onClick={handleCopy}
        title="Copy ID to clipboard"
      >
        {copied ? (
          <Check className="h-3 w-3 text-green-600" />
        ) : (
          <Copy className="h-3 w-3" />
        )}
      </Button>
    </div>
  )
}
