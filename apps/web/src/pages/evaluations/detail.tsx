import { useParams, Link, useNavigate } from "react-router-dom"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { evaluationsApi } from "@/lib/api"
import type { EvaluationStatus } from "@/lib/api"
import { Button } from "@/components/ui/button"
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
  Target,
  Clock,
  BarChart3,
  CheckCircle2,
  XCircle,
  Layers,
} from "lucide-react"
import { formatDate } from "@/lib/utils"
import { IdDisplay } from "@/components/id-display"

const statusColors: Record<EvaluationStatus, "default" | "secondary" | "success" | "destructive" | "warning"> = {
  pending: "secondary",
  running: "warning",
  completed: "success",
  failed: "destructive",
}

export default function EvaluationDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { toast } = useToast()

  const { data: evalSet, isLoading } = useQuery({
    queryKey: ["evaluations", id],
    queryFn: () => evaluationsApi.getSet(id!),
    enabled: !!id,
  })

  const { data: runs } = useQuery({
    queryKey: ["evaluation-runs", id],
    queryFn: () => evaluationsApi.listRuns(0, 10, undefined, id),
    enabled: !!id,
    refetchInterval: 3000, // Refresh every 3 seconds to see updates
  })

  const latestRunId = runs?.items[0]?.id

  const { data: latestRunDetails } = useQuery({
    queryKey: ["evaluation-run-details", latestRunId],
    queryFn: () => evaluationsApi.getRun(latestRunId!),
    enabled: !!latestRunId,
  })

  const runMutation = useMutation({
    mutationFn: (indexId: string) =>
      evaluationsApi.run({
        evaluation_set_id: id!,
        index_id: indexId,
        async_processing: true,
      }),
    onSuccess: (data) => {
      console.log("Evaluation run started:", data)
      queryClient.invalidateQueries({ queryKey: ["evaluations", id] })
      toast({
        title: "Evaluation started",
        description: `Run ID: ${data.run_id}. Check the Jobs page to see progress.`,
      })
    },
    onError: (error) => {
      console.error("Error starting evaluation:", error)
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: () => evaluationsApi.deleteSet(id!),
    onSuccess: () => {
      toast({ title: "Evaluation deleted" })
      navigate("/evaluations")
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-48" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (!evalSet) {
    return (
      <div className="flex flex-col items-center justify-center py-12">
        <h2 className="text-xl font-semibold">Evaluation not found</h2>
        <Button asChild className="mt-4">
          <Link to="/evaluations">Back to Evaluations</Link>
        </Button>
      </div>
    )
  }

  const totalQuestions = evalSet.questions?.length || 0
  const latestRun = runs?.items[0] // Most recent run

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link to="/evaluations">
              <ArrowLeft className="h-4 w-4" />
            </Link>
          </Button>
          <div>
            <h1 className="text-3xl font-bold">{evalSet.name}</h1>
            {evalSet.description && (
              <p className="text-muted-foreground">{evalSet.description}</p>
            )}
            <div className="mt-1">
              <IdDisplay id={evalSet.id} truncateLength={12} />
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button
            onClick={() => {
              const indexId = evalSet.metadata?.created_with_index_id
              if (!indexId) {
                toast({
                  title: "Error",
                  description: "This evaluation set doesn't have an associated index. Please create a new evaluation set.",
                  variant: "destructive",
                })
                return
              }
              console.log("Running evaluation with index:", indexId)
              runMutation.mutate(indexId)
            }}
            disabled={runMutation.isPending}
          >
            <Play className="mr-2 h-4 w-4" />
            {runMutation.isPending ? "Starting..." : "Run Evaluation"}
          </Button>
          <Button
            variant="destructive"
            onClick={() => {
              if (confirm("Are you sure you want to delete this evaluation?")) {
                deleteMutation.mutate()
              }
            }}
          >
            <Trash2 className="mr-2 h-4 w-4" />
            Delete
          </Button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Target className="h-4 w-4" />
              Questions
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalQuestions}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <BarChart3 className="h-4 w-4" />
              Total Runs
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {runs?.total || 0}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Layers className="h-4 w-4" />
              Target Index
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-lg font-medium">
              {evalSet.metadata?.created_with_index_name || "-"}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Clock className="h-4 w-4" />
              Last Run
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-lg font-medium">
              {latestRun?.created_at
                ? formatDate(latestRun.created_at)
                : "Never"}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Evaluation Runs */}
      {runs && runs.items.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Recent Runs</CardTitle>
            <CardDescription>
              Evaluation runs for this test set
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {runs.items.map((run) => (
                <div
                  key={run.id}
                  className="flex items-center justify-between border-b pb-2 last:border-0"
                >
                  <div>
                    <p className="font-medium">Run {run.id.slice(0, 8)}</p>
                    <p className="text-sm text-muted-foreground">
                      {formatDate(run.created_at)}
                    </p>
                  </div>
                  <div className="text-right">
                    {run.metrics.avg_answer_similarity !== undefined && (
                      <p className="text-sm">
                        Answer Similarity: {(run.metrics.avg_answer_similarity * 100).toFixed(1)}%
                      </p>
                    )}
                    <p className="text-sm">
                      Recall@5: {(run.metrics.recall_at_5 * 100).toFixed(1)}%
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      <Tabs defaultValue="results">
        <TabsList>
          <TabsTrigger value="results">Results</TabsTrigger>
          <TabsTrigger value="questions">Questions</TabsTrigger>
          <TabsTrigger value="metrics">Metrics</TabsTrigger>
        </TabsList>

        <TabsContent value="results">
          <Card>
            <CardHeader>
              <CardTitle>Evaluation Results</CardTitle>
              <CardDescription>
                Detailed results from the latest run
              </CardDescription>
            </CardHeader>
            <CardContent>
              {!latestRunDetails || !latestRunDetails.detailed_results || latestRunDetails.detailed_results.length === 0 ? (
                <div className="flex flex-col items-center py-8">
                  <BarChart3 className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">
                    No results yet. Run the evaluation to see results.
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  {latestRunDetails.detailed_results.map((result: any, i: number) => (
                    <div key={i} className="border rounded-lg p-4 space-y-3">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold">Question {i + 1}</span>
                            {result.answer_similarity !== null && result.answer_similarity !== undefined && (
                              <Badge variant={
                                result.answer_similarity >= 0.8 ? "default" :
                                result.answer_similarity >= 0.5 ? "secondary" : "destructive"
                              }>
                                Similarity: {(result.answer_similarity * 100).toFixed(1)}%
                              </Badge>
                            )}
                            <Badge variant="outline">
                              Recall: {(result.recall * 100).toFixed(0)}%
                            </Badge>
                          </div>
                          <p className="mt-2 text-sm font-medium">{result.question}</p>
                        </div>
                        <span className="text-xs text-muted-foreground">
                          {result.latency_ms.toFixed(0)}ms
                        </span>
                      </div>

                      {result.generated_answer && (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground">Generated Answer:</p>
                          <p className="text-sm bg-muted p-3 rounded">{result.generated_answer}</p>
                        </div>
                      )}

                      {result.expected_answer && (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground">Expected Answer:</p>
                          <p className="text-sm bg-muted/50 p-3 rounded border border-dashed">
                            {result.expected_answer}
                          </p>
                        </div>
                      )}

                      {result.retrieved_sources && result.retrieved_sources.length > 0 && (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground">
                            Retrieved Sources ({result.retrieved_sources.length}):
                          </p>
                          <div className="flex flex-wrap gap-1">
                            {result.retrieved_sources.slice(0, 3).map((source: string, idx: number) => (
                              <Badge key={idx} variant="outline" className="text-xs">
                                {source}
                              </Badge>
                            ))}
                            {result.retrieved_sources.length > 3 && (
                              <Badge variant="outline" className="text-xs">
                                +{result.retrieved_sources.length - 3} more
                              </Badge>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="questions">
          <Card>
            <CardHeader>
              <CardTitle>Test Questions</CardTitle>
              <CardDescription>
                Questions in this evaluation set
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="w-[50px]">#</TableHead>
                    <TableHead>Question</TableHead>
                    <TableHead>Expected Answer</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {evalSet.questions?.map((q, i) => (
                    <TableRow key={i}>
                      <TableCell className="font-medium">{i + 1}</TableCell>
                      <TableCell>{q.question}</TableCell>
                      <TableCell className="text-muted-foreground">
                        {q.expected_answer || "-"}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="metrics">
          <Card>
            <CardHeader>
              <CardTitle>Aggregate Metrics</CardTitle>
              <CardDescription>
                Metrics from the latest evaluation run
              </CardDescription>
            </CardHeader>
            <CardContent>
              {!latestRunDetails ? (
                <div className="flex flex-col items-center py-8">
                  <BarChart3 className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">
                    Metrics will be available after running an evaluation.
                  </p>
                </div>
              ) : (
                <div className="grid gap-6 md:grid-cols-2">
                  <div className="space-y-4">
                    <h4 className="font-medium">Retrieval Metrics</h4>
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span>Recall@3</span>
                        <span className="font-medium">
                          {(latestRunDetails.metrics.recall_at_3 * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>Recall@5</span>
                        <span className="font-medium">
                          {(latestRunDetails.metrics.recall_at_5 * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>Recall@10</span>
                        <span className="font-medium">
                          {(latestRunDetails.metrics.recall_at_10 * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>MRR</span>
                        <span className="font-medium">
                          {latestRunDetails.metrics.mrr.toFixed(3)}
                        </span>
                      </div>
                    </div>

                    <h4 className="font-medium mt-4">Context Entity Recall</h4>
                    <p className="text-xs text-muted-foreground mb-2">
                      Measures how well retrieved contexts contain entities from expected answers
                    </p>
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span>CER@3</span>
                        <span className="font-medium">
                          {(latestRunDetails.metrics.cer_at_3 * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>CER@5</span>
                        <span className="font-medium">
                          {(latestRunDetails.metrics.cer_at_5 * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>CER@10</span>
                        <span className="font-medium">
                          {(latestRunDetails.metrics.cer_at_10 * 100).toFixed(1)}%
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <h4 className="font-medium">Performance</h4>
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span>Average Latency</span>
                        <span className="font-medium">
                          {latestRunDetails.metrics.avg_latency_ms.toFixed(0)}ms
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>Total Questions</span>
                        <span className="font-medium">
                          {latestRunDetails.metrics.total_queries}
                        </span>
                      </div>
                      {latestRunDetails.metrics.avg_answer_similarity !== null && (
                        <>
                          <div className="flex items-center justify-between text-sm">
                            <span>Avg Answer Similarity</span>
                            <span className="font-medium">
                              {(latestRunDetails.metrics.avg_answer_similarity * 100).toFixed(1)}%
                            </span>
                          </div>
                          <div className="flex items-center justify-between text-sm">
                            <span>Questions with Answers</span>
                            <span className="font-medium">
                              {latestRunDetails.metrics.questions_with_answers}
                            </span>
                          </div>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
