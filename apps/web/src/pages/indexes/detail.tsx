import { useParams, Link, useNavigate } from "react-router-dom"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { indexesApi, queriesApi } from "@/lib/api"
import type { IndexStatus } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { Skeleton } from "@/components/ui/skeleton"
import { Progress } from "@/components/ui/progress"
import { useToast } from "@/hooks/use-toast"
import {
  ArrowLeft,
  Play,
  Trash2,
  RefreshCw,
  MessageSquare,
  Settings,
  Database,
  Clock,
  Layers,
} from "lucide-react"
import { formatDate } from "@/lib/utils"
import { IdDisplay } from "@/components/id-display"
import { useState } from "react"

const statusColors: Record<IndexStatus, "default" | "secondary" | "success" | "destructive" | "warning"> = {
  pending: "secondary",
  building: "warning",
  ready: "success",
  failed: "destructive",
}

export default function IndexDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const [testQuery, setTestQuery] = useState("")
  const [queryResult, setQueryResult] = useState<string | null>(null)
  const [queryLoading, setQueryLoading] = useState(false)

  const { data: index, isLoading } = useQuery({
    queryKey: ["indexes", id],
    queryFn: () => indexesApi.get(id!),
    enabled: !!id,
    refetchInterval: (data) => {
      // Refresh more frequently when building
      if (data?.state?.data?.status === "building") return 3000
      return false
    },
  })

  const { data: history } = useQuery({
    queryKey: ["queries", "index", id],
    queryFn: () => queriesApi.list(0, 10, id),
    enabled: !!id,
  })

  const buildMutation = useMutation({
    mutationFn: () => indexesApi.build(id!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["indexes", id] })
      toast({ title: "Build started" })
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: () => indexesApi.delete(id!),
    onSuccess: () => {
      toast({ title: "Index deleted" })
      navigate("/indexes")
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const handleTestQuery = async () => {
    if (!testQuery.trim() || !id) return
    setQueryLoading(true)
    try {
      const result = await queriesApi.query({
        index_id: id,
        query: testQuery,
        top_k: 5,
      })
      setQueryResult(result.answer)
    } catch (error) {
      toast({
        title: "Query failed",
        description: error instanceof Error ? error.message : "Unknown error",
        variant: "destructive",
      })
    } finally {
      setQueryLoading(false)
    }
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-48" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (!index) {
    return (
      <div className="flex flex-col items-center justify-center py-12">
        <h2 className="text-xl font-semibold">Index not found</h2>
        <Button asChild className="mt-4">
          <Link to="/indexes">Back to Indexes</Link>
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link to="/indexes">
              <ArrowLeft className="h-4 w-4" />
            </Link>
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-3xl font-bold">{index.name}</h1>
              <Badge variant={statusColors[index.status]}>{index.status}</Badge>
            </div>
            {index.description && (
              <p className="text-muted-foreground">{index.description}</p>
            )}
            <div className="mt-1">
              <IdDisplay id={index.id} truncateLength={12} />
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {index.status === "pending" && (
            <Button onClick={() => buildMutation.mutate()}>
              <Play className="mr-2 h-4 w-4" />
              Build Index
            </Button>
          )}
          {index.status === "failed" && (
            <Button onClick={() => buildMutation.mutate()}>
              <RefreshCw className="mr-2 h-4 w-4" />
              Retry Build
            </Button>
          )}
          {index.status === "ready" && (
            <Button asChild>
              <Link to={`/chat?index=${id}`}>
                <MessageSquare className="mr-2 h-4 w-4" />
                Chat
              </Link>
            </Button>
          )}
          <Button
            variant="destructive"
            onClick={() => {
              if (confirm("Are you sure you want to delete this index?")) {
                deleteMutation.mutate()
              }
            }}
          >
            <Trash2 className="mr-2 h-4 w-4" />
            Delete
          </Button>
        </div>
      </div>

      {/* Building Progress */}
      {index.status === "building" && (
        <Card className="border-blue-200 bg-blue-50">
          <CardContent className="py-4">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-blue-800">
                  Building index...
                </p>
                <span className="text-sm text-blue-600">
                  {index.build_progress || 0}%
                </span>
              </div>
              <Progress value={index.build_progress || 0} />
            </div>
          </CardContent>
        </Card>
      )}

      {/* Error Message */}
      {index.status === "failed" && index.error_message && (
        <Card className="border-red-200 bg-red-50">
          <CardContent className="py-4">
            <p className="text-sm text-red-800">
              <strong>Error:</strong> {index.error_message}
            </p>
          </CardContent>
        </Card>
      )}

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Layers className="h-4 w-4" />
              Chunks
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{index.chunk_count}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Database className="h-4 w-4" />
              Dataset
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Link
              to={`/datasets/${index.dataset_id}`}
              className="text-lg font-medium hover:underline"
            >
              {index.dataset_name}
            </Link>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Settings className="h-4 w-4" />
              Configuration
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Link
              to={`/configs/${index.config_id}`}
              className="text-lg font-medium hover:underline"
            >
              {index.config_name}
            </Link>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Clock className="h-4 w-4" />
              Created
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-lg font-medium">
              {formatDate(index.created_at)}
            </div>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="test">
        <TabsList>
          <TabsTrigger value="test">Test Query</TabsTrigger>
          <TabsTrigger value="history">Query History</TabsTrigger>
          <TabsTrigger value="config">Configuration</TabsTrigger>
        </TabsList>

        <TabsContent value="test">
          <Card>
            <CardHeader>
              <CardTitle>Test Query</CardTitle>
              <CardDescription>
                Test this index with a sample query
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex gap-2">
                <Input
                  placeholder="Enter your question..."
                  value={testQuery}
                  onChange={(e) => setTestQuery(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleTestQuery()}
                  disabled={index.status !== "ready" || queryLoading}
                />
                <Button
                  onClick={handleTestQuery}
                  disabled={
                    index.status !== "ready" ||
                    !testQuery.trim() ||
                    queryLoading
                  }
                >
                  {queryLoading ? "Querying..." : "Query"}
                </Button>
              </div>
              {index.status !== "ready" && (
                <p className="text-sm text-muted-foreground">
                  Index must be ready before querying.
                </p>
              )}
              {queryResult && (
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm">Answer</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="whitespace-pre-wrap">{queryResult}</p>
                  </CardContent>
                </Card>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="history">
          <Card>
            <CardHeader>
              <CardTitle>Query History</CardTitle>
              <CardDescription>
                Recent queries against this index
              </CardDescription>
            </CardHeader>
            <CardContent>
              {history?.items.length === 0 ? (
                <div className="flex flex-col items-center py-8">
                  <MessageSquare className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">
                    No queries yet. Try testing the index above.
                  </p>
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Query</TableHead>
                      <TableHead>Results</TableHead>
                      <TableHead>Latency</TableHead>
                      <TableHead>Date</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {history?.items.map((query) => (
                      <TableRow key={query.id}>
                        <TableCell className="max-w-md truncate">
                          {query.query}
                        </TableCell>
                        <TableCell>{query.num_results}</TableCell>
                        <TableCell>{query.latency_ms}ms</TableCell>
                        <TableCell>{formatDate(query.created_at)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="config">
          <Card>
            <CardHeader>
              <CardTitle>Index Configuration</CardTitle>
              <CardDescription>
                Settings used to build this index
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <h4 className="font-medium">Chunking</h4>
                  <div className="text-sm space-y-1">
                    <p>
                      <span className="text-muted-foreground">Strategy:</span>{" "}
                      {index.config_snapshot?.chunking?.strategy || "N/A"}
                    </p>
                    <p>
                      <span className="text-muted-foreground">Chunk Size:</span>{" "}
                      {index.config_snapshot?.chunking?.chunk_size || "N/A"} tokens
                    </p>
                    <p>
                      <span className="text-muted-foreground">Overlap:</span>{" "}
                      {index.config_snapshot?.chunking?.chunk_overlap || "N/A"} tokens
                    </p>
                  </div>
                </div>
                <div className="space-y-2">
                  <h4 className="font-medium">Embedding</h4>
                  <div className="text-sm space-y-1">
                    <p>
                      <span className="text-muted-foreground">Provider:</span>{" "}
                      {index.config_snapshot?.embedding?.provider || "N/A"}
                    </p>
                    <p>
                      <span className="text-muted-foreground">Model:</span>{" "}
                      {index.config_snapshot?.embedding?.model_name || "N/A"}
                    </p>
                  </div>
                </div>
                <div className="space-y-2">
                  <h4 className="font-medium">Retrieval</h4>
                  <div className="text-sm space-y-1">
                    <p>
                      <span className="text-muted-foreground">Mode:</span>{" "}
                      {index.config_snapshot?.retrieval?.mode || "N/A"}
                    </p>
                    <p>
                      <span className="text-muted-foreground">Top K:</span>{" "}
                      {index.config_snapshot?.retrieval?.top_k || "N/A"}
                    </p>
                    <p>
                      <span className="text-muted-foreground">Reranking:</span>{" "}
                      {index.config_snapshot?.retrieval?.enable_rerank ? "Enabled" : "Disabled"}
                    </p>
                  </div>
                </div>
                <div className="space-y-2">
                  <h4 className="font-medium">LLM</h4>
                  <div className="text-sm space-y-1">
                    <p>
                      <span className="text-muted-foreground">Provider:</span>{" "}
                      {index.config_snapshot?.llm?.provider || "N/A"}
                    </p>
                    <p>
                      <span className="text-muted-foreground">Model:</span>{" "}
                      {index.config_snapshot?.llm?.model_name || "N/A"}
                    </p>
                    <p>
                      <span className="text-muted-foreground">Temperature:</span>{" "}
                      {index.config_snapshot?.llm?.temperature || "N/A"}
                    </p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
