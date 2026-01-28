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
    queryFn: () => evaluationsApi.get(id!),
    enabled: !!id,
    refetchInterval: (data) => {
      if (data?.state?.data?.status === "running") return 3000
      return false
    },
  })

  const runMutation = useMutation({
    mutationFn: () => evaluationsApi.run(id!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["evaluations", id] })
      toast({ title: "Evaluation started" })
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
    mutationFn: () => evaluationsApi.delete(id!),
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

  const completedQuestions = evalSet.results?.filter((r) => r.score !== null).length || 0
  const totalQuestions = evalSet.questions?.length || 0
  const progress = totalQuestions > 0 ? (completedQuestions / totalQuestions) * 100 : 0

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
            <div className="flex items-center gap-2">
              <h1 className="text-3xl font-bold">{evalSet.name}</h1>
              <Badge variant={statusColors[evalSet.status]}>
                {evalSet.status}
              </Badge>
            </div>
            {evalSet.description && (
              <p className="text-muted-foreground">{evalSet.description}</p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2">
          {evalSet.status === "pending" && (
            <Button onClick={() => runMutation.mutate()}>
              <Play className="mr-2 h-4 w-4" />
              Run Evaluation
            </Button>
          )}
          {evalSet.status === "failed" && (
            <Button onClick={() => runMutation.mutate()}>
              <RefreshCw className="mr-2 h-4 w-4" />
              Retry
            </Button>
          )}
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

      {/* Running Progress */}
      {evalSet.status === "running" && (
        <Card className="border-blue-200 bg-blue-50">
          <CardContent className="py-4">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-blue-800">
                  Running evaluation...
                </p>
                <span className="text-sm text-blue-600">
                  {completedQuestions}/{totalQuestions} questions
                </span>
              </div>
              <Progress value={progress} />
            </div>
          </CardContent>
        </Card>
      )}

      {/* Error Message */}
      {evalSet.status === "failed" && evalSet.error_message && (
        <Card className="border-red-200 bg-red-50">
          <CardContent className="py-4">
            <p className="text-sm text-red-800">
              <strong>Error:</strong> {evalSet.error_message}
            </p>
          </CardContent>
        </Card>
      )}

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
              Average Score
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {evalSet.average_score !== null
                ? `${(evalSet.average_score * 100).toFixed(1)}%`
                : "-"}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Layers className="h-4 w-4" />
              Index
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Link
              to={`/indexes/${evalSet.index_id}`}
              className="text-lg font-medium hover:underline"
            >
              {evalSet.index_name}
            </Link>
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
              {evalSet.completed_at
                ? formatDate(evalSet.completed_at)
                : "Never"}
            </div>
          </CardContent>
        </Card>
      </div>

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
                Detailed results for each question
              </CardDescription>
            </CardHeader>
            <CardContent>
              {!evalSet.results || evalSet.results.length === 0 ? (
                <div className="flex flex-col items-center py-8">
                  <BarChart3 className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">
                    No results yet. Run the evaluation to see results.
                  </p>
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-[50px]">#</TableHead>
                      <TableHead>Question</TableHead>
                      <TableHead>Score</TableHead>
                      <TableHead>Latency</TableHead>
                      <TableHead>Status</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {evalSet.results.map((result, i) => (
                      <TableRow key={result.id}>
                        <TableCell className="font-medium">{i + 1}</TableCell>
                        <TableCell className="max-w-md">
                          <p className="truncate">{result.question}</p>
                          {result.answer && (
                            <p className="text-sm text-muted-foreground truncate mt-1">
                              {result.answer}
                            </p>
                          )}
                        </TableCell>
                        <TableCell>
                          {result.score !== null ? (
                            <Badge
                              variant={
                                result.score >= 0.8
                                  ? "success"
                                  : result.score >= 0.5
                                  ? "warning"
                                  : "destructive"
                              }
                            >
                              {(result.score * 100).toFixed(0)}%
                            </Badge>
                          ) : (
                            "-"
                          )}
                        </TableCell>
                        <TableCell>
                          {result.latency_ms ? `${result.latency_ms}ms` : "-"}
                        </TableCell>
                        <TableCell>
                          {result.score !== null ? (
                            <CheckCircle2 className="h-4 w-4 text-green-600" />
                          ) : result.error ? (
                            <XCircle className="h-4 w-4 text-red-600" />
                          ) : (
                            <Clock className="h-4 w-4 text-muted-foreground" />
                          )}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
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
                Overall evaluation statistics
              </CardDescription>
            </CardHeader>
            <CardContent>
              {evalSet.status !== "completed" ? (
                <div className="flex flex-col items-center py-8">
                  <BarChart3 className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">
                    Metrics will be available after the evaluation completes.
                  </p>
                </div>
              ) : (
                <div className="grid gap-6 md:grid-cols-2">
                  <div className="space-y-4">
                    <h4 className="font-medium">Score Distribution</h4>
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span>Excellent (80-100%)</span>
                        <span className="font-medium">
                          {evalSet.results?.filter((r) => r.score !== null && r.score >= 0.8).length || 0}
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>Good (50-79%)</span>
                        <span className="font-medium">
                          {evalSet.results?.filter((r) => r.score !== null && r.score >= 0.5 && r.score < 0.8).length || 0}
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>Poor (0-49%)</span>
                        <span className="font-medium">
                          {evalSet.results?.filter((r) => r.score !== null && r.score < 0.5).length || 0}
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
                          {evalSet.results && evalSet.results.length > 0
                            ? `${Math.round(
                                evalSet.results.reduce((sum, r) => sum + (r.latency_ms || 0), 0) /
                                  evalSet.results.filter((r) => r.latency_ms).length
                              )}ms`
                            : "-"}
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>Success Rate</span>
                        <span className="font-medium">
                          {evalSet.results && evalSet.results.length > 0
                            ? `${(
                                (evalSet.results.filter((r) => r.score !== null).length /
                                  evalSet.results.length) *
                                100
                              ).toFixed(0)}%`
                            : "-"}
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span>Errors</span>
                        <span className="font-medium">
                          {evalSet.results?.filter((r) => r.error).length || 0}
                        </span>
                      </div>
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
