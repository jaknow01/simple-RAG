import { useState, useRef, useEffect } from "react"
import { useSearchParams } from "react-router-dom"
import { useQuery, useMutation } from "@tanstack/react-query"
import { indexesApi, queriesApi } from "@/lib/api"
import type { QueryResult, RetrievedChunk } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Separator } from "@/components/ui/separator"
import { Slider } from "@/components/ui/slider"
import { Switch } from "@/components/ui/switch"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import {
  Send,
  Settings,
  Loader2,
  ChevronDown,
  FileText,
  MessageSquare,
  User,
  Bot,
} from "lucide-react"
import { cn } from "@/lib/utils"

interface Message {
  id: string
  role: "user" | "assistant"
  content: string
  chunks?: RetrievedChunk[]
  latency?: number
}

export default function ChatPage() {
  const [searchParams] = useSearchParams()
  const initialIndexId = searchParams.get("index")

  const [indexId, setIndexId] = useState(initialIndexId || "")
  const [query, setQuery] = useState("")
  const [messages, setMessages] = useState<Message[]>([])
  const [topK, setTopK] = useState(5)
  const [showSources, setShowSources] = useState(true)
  const [temperature, setTemperature] = useState(0.7)

  const scrollRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const { data: indexes, isLoading: loadingIndexes } = useQuery({
    queryKey: ["indexes"],
    queryFn: () => indexesApi.list(0, 100),
  })

  const readyIndexes = indexes?.items.filter((i) => i.status === "ready") || []

  const queryMutation = useMutation({
    mutationFn: (queryText: string) =>
      queriesApi.query({
        index_id: indexId,
        query: queryText,
        top_k: topK,
        temperature,
      }),
    onSuccess: (result: QueryResult) => {
      const assistantMessage: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: result.answer,
        chunks: result.chunks,
        latency: result.latency_ms,
      }
      setMessages((prev) => [...prev, assistantMessage])
    },
    onError: (error) => {
      const errorMessage: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: `Error: ${error instanceof Error ? error.message : "Unknown error occurred"}`,
      }
      setMessages((prev) => [...prev, errorMessage])
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim() || !indexId || queryMutation.isPending) return

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: query,
    }
    setMessages((prev) => [...prev, userMessage])
    queryMutation.mutate(query)
    setQuery("")
  }

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages])

  useEffect(() => {
    inputRef.current?.focus()
  }, [indexId])

  const clearChat = () => {
    setMessages([])
  }

  return (
    <div className="flex h-[calc(100vh-8rem)] gap-4">
      {/* Main Chat Area */}
      <div className="flex flex-1 flex-col">
        {/* Index Selector */}
        <Card className="mb-4">
          <CardContent className="flex items-center gap-4 py-3">
            <Label htmlFor="index-select" className="whitespace-nowrap">
              Select Index:
            </Label>
            {loadingIndexes ? (
              <Skeleton className="h-10 w-64" />
            ) : readyIndexes.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                No ready indexes available. Build an index first.
              </p>
            ) : (
              <Select value={indexId} onValueChange={setIndexId}>
                <SelectTrigger id="index-select" className="w-64">
                  <SelectValue placeholder="Choose an index" />
                </SelectTrigger>
                <SelectContent>
                  {readyIndexes.map((index) => (
                    <SelectItem key={index.id} value={index.id}>
                      {index.name} ({index.chunk_count} chunks)
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
            <div className="flex-1" />
            <Sheet>
              <SheetTrigger asChild>
                <Button variant="outline" size="icon">
                  <Settings className="h-4 w-4" />
                </Button>
              </SheetTrigger>
              <SheetContent>
                <SheetHeader>
                  <SheetTitle>Query Settings</SheetTitle>
                  <SheetDescription>
                    Adjust retrieval and generation parameters
                  </SheetDescription>
                </SheetHeader>
                <div className="space-y-6 py-6">
                  <div className="space-y-2">
                    <Label>Top K Results: {topK}</Label>
                    <Slider
                      value={[topK]}
                      onValueChange={([v]) => setTopK(v)}
                      min={1}
                      max={20}
                      step={1}
                    />
                    <p className="text-xs text-muted-foreground">
                      Number of chunks to retrieve
                    </p>
                  </div>
                  <Separator />
                  <div className="space-y-2">
                    <Label>Temperature: {temperature}</Label>
                    <Slider
                      value={[temperature]}
                      onValueChange={([v]) => setTemperature(v)}
                      min={0}
                      max={1}
                      step={0.1}
                    />
                    <p className="text-xs text-muted-foreground">
                      Higher = more creative, lower = more focused
                    </p>
                  </div>
                  <Separator />
                  <div className="flex items-center justify-between">
                    <div className="space-y-0.5">
                      <Label>Show Sources</Label>
                      <p className="text-xs text-muted-foreground">
                        Display retrieved chunks
                      </p>
                    </div>
                    <Switch
                      checked={showSources}
                      onCheckedChange={setShowSources}
                    />
                  </div>
                  <Separator />
                  <Button
                    variant="outline"
                    className="w-full"
                    onClick={clearChat}
                  >
                    Clear Chat History
                  </Button>
                </div>
              </SheetContent>
            </Sheet>
          </CardContent>
        </Card>

        {/* Messages */}
        <Card className="flex-1 flex flex-col overflow-hidden">
          <ScrollArea ref={scrollRef} className="flex-1 p-4">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <MessageSquare className="h-12 w-12 text-muted-foreground" />
                <h3 className="mt-4 text-lg font-semibold">Start a conversation</h3>
                <p className="text-muted-foreground max-w-sm">
                  {indexId
                    ? "Ask a question about your documents."
                    : "Select an index to begin querying."}
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {messages.map((message) => (
                  <div
                    key={message.id}
                    className={cn(
                      "flex gap-3",
                      message.role === "user" ? "justify-end" : "justify-start"
                    )}
                  >
                    {message.role === "assistant" && (
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground">
                        <Bot className="h-4 w-4" />
                      </div>
                    )}
                    <div
                      className={cn(
                        "max-w-[80%] space-y-2",
                        message.role === "user" ? "text-right" : ""
                      )}
                    >
                      <div
                        className={cn(
                          "rounded-lg px-4 py-2",
                          message.role === "user"
                            ? "bg-primary text-primary-foreground"
                            : "bg-muted"
                        )}
                      >
                        <p className="whitespace-pre-wrap">{message.content}</p>
                      </div>
                      {message.latency && (
                        <p className="text-xs text-muted-foreground">
                          {message.latency}ms
                        </p>
                      )}
                      {showSources &&
                        message.chunks &&
                        message.chunks.length > 0 && (
                          <Collapsible>
                            <CollapsibleTrigger asChild>
                              <Button
                                variant="ghost"
                                size="sm"
                                className="gap-1"
                              >
                                <FileText className="h-3 w-3" />
                                {message.chunks.length} source
                                {message.chunks.length !== 1 ? "s" : ""}
                                <ChevronDown className="h-3 w-3" />
                              </Button>
                            </CollapsibleTrigger>
                            <CollapsibleContent className="space-y-2 pt-2">
                              {message.chunks.map((chunk, i) => (
                                <Card key={i} className="text-sm">
                                  <CardHeader className="py-2 px-3">
                                    <div className="flex items-center justify-between">
                                      <span className="font-medium truncate max-w-[200px]">
                                        {chunk.document_name}
                                      </span>
                                      <Badge variant="secondary">
                                        {(chunk.score * 100).toFixed(1)}%
                                      </Badge>
                                    </div>
                                  </CardHeader>
                                  <CardContent className="py-2 px-3">
                                    <p className="text-muted-foreground line-clamp-3">
                                      {chunk.content}
                                    </p>
                                  </CardContent>
                                </Card>
                              ))}
                            </CollapsibleContent>
                          </Collapsible>
                        )}
                    </div>
                    {message.role === "user" && (
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary">
                        <User className="h-4 w-4" />
                      </div>
                    )}
                  </div>
                ))}
                {queryMutation.isPending && (
                  <div className="flex gap-3">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground">
                      <Bot className="h-4 w-4" />
                    </div>
                    <div className="flex items-center gap-2 rounded-lg bg-muted px-4 py-2">
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span className="text-sm text-muted-foreground">
                        Thinking...
                      </span>
                    </div>
                  </div>
                )}
              </div>
            )}
          </ScrollArea>

          {/* Input */}
          <div className="border-t p-4">
            <form onSubmit={handleSubmit} className="flex gap-2">
              <Input
                ref={inputRef}
                placeholder={
                  indexId
                    ? "Ask a question..."
                    : "Select an index to start chatting"
                }
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                disabled={!indexId || queryMutation.isPending}
                className="flex-1"
              />
              <Button
                type="submit"
                disabled={!indexId || !query.trim() || queryMutation.isPending}
              >
                {queryMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
              </Button>
            </form>
          </div>
        </Card>
      </div>
    </div>
  )
}
