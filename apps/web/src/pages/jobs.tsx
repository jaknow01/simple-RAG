import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { jobsApi } from "@/lib/api"
import type { JobStatus, JobType } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Skeleton } from "@/components/ui/skeleton"
import { Progress } from "@/components/ui/progress"
import { useToast } from "@/hooks/use-toast"
import {
  Activity,
  CheckCircle2,
  XCircle,
  Clock,
  Loader2,
  StopCircle,
  RefreshCw,
} from "lucide-react"
import { formatDate } from "@/lib/utils"
import { IdDisplay } from "@/components/id-display"

const statusColors: Record<JobStatus, "default" | "secondary" | "success" | "destructive" | "warning"> = {
  pending: "secondary",
  running: "warning",
  completed: "success",
  failed: "destructive",
  cancelled: "default",
}

const jobTypeLabels: Record<JobType, string> = {
  parse_document: "Parse Document",
  build_index: "Build Index",
  run_evaluation: "Run Evaluation",
  generate_embeddings: "Generate Embeddings",
}

const StatusIcon = ({ status }: { status: JobStatus }) => {
  switch (status) {
    case "completed":
      return <CheckCircle2 className="h-4 w-4 text-green-600" />
    case "failed":
      return <XCircle className="h-4 w-4 text-red-600" />
    case "running":
      return <Loader2 className="h-4 w-4 text-blue-600 animate-spin" />
    case "cancelled":
      return <StopCircle className="h-4 w-4 text-gray-600" />
    default:
      return <Clock className="h-4 w-4 text-muted-foreground" />
  }
}

export default function JobsPage() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  const { data: allJobs, isLoading } = useQuery({
    queryKey: ["jobs"],
    queryFn: () => jobsApi.list(0, 100),
  })

  const { data: runningJobs } = useQuery({
    queryKey: ["jobs", "running"],
    queryFn: jobsApi.listRunning,
    refetchInterval: 3000,
  })

  const cancelMutation = useMutation({
    mutationFn: (id: string) => jobsApi.cancel(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] })
      toast({ title: "Job cancelled" })
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const retryMutation = useMutation({
    mutationFn: (id: string) => jobsApi.retry(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] })
      toast({ title: "Job retried" })
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const completedJobs = allJobs?.items.filter((j) => j.status === "completed") || []
  const failedJobs = allJobs?.items.filter((j) => j.status === "failed") || []
  const pendingJobs = allJobs?.items.filter((j) => j.status === "pending") || []

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Jobs</h1>
          <p className="text-muted-foreground">
            Monitor background tasks and processing jobs
          </p>
        </div>
        <Button
          variant="outline"
          onClick={() => queryClient.invalidateQueries({ queryKey: ["jobs"] })}
        >
          <RefreshCw className="mr-2 h-4 w-4" />
          Refresh
        </Button>
      </div>

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Running</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <Loader2 className="h-5 w-5 text-blue-600 animate-spin" />
              <span className="text-2xl font-bold">
                {runningJobs?.length || 0}
              </span>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Pending</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <Clock className="h-5 w-5 text-muted-foreground" />
              <span className="text-2xl font-bold">{pendingJobs.length}</span>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Completed</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-green-600" />
              <span className="text-2xl font-bold">{completedJobs.length}</span>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Failed</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <XCircle className="h-5 w-5 text-red-600" />
              <span className="text-2xl font-bold">{failedJobs.length}</span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Running Jobs */}
      {runningJobs && runningJobs.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Activity className="h-5 w-5" />
              Currently Running
            </CardTitle>
            <CardDescription>
              Jobs that are currently being processed
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {runningJobs.map((job) => (
                <div
                  key={job.id}
                  className="flex items-center justify-between rounded-lg border p-4"
                >
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
                      <span className="font-medium">
                        {jobTypeLabels[job.job_type]}
                      </span>
                      <Badge variant="warning">Running</Badge>
                    </div>
                    <p className="mt-1 text-sm text-muted-foreground">
                      Started {formatDate(job.created_at)}
                    </p>
                    {job.progress !== undefined && (
                      <div className="mt-2 space-y-1">
                        <Progress value={job.progress} className="h-2" />
                        <p className="text-xs text-muted-foreground">
                          {job.progress}% complete
                        </p>
                      </div>
                    )}
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => cancelMutation.mutate(job.id)}
                    disabled={cancelMutation.isPending}
                  >
                    <StopCircle className="mr-1 h-3 w-3" />
                    Cancel
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* All Jobs */}
      <Card>
        <CardHeader>
          <CardTitle>Job History</CardTitle>
          <CardDescription>
            {allJobs?.total} job{allJobs?.total !== 1 ? "s" : ""} total
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Tabs defaultValue="all">
            <TabsList>
              <TabsTrigger value="all">All ({allJobs?.total || 0})</TabsTrigger>
              <TabsTrigger value="completed">
                Completed ({completedJobs.length})
              </TabsTrigger>
              <TabsTrigger value="failed">Failed ({failedJobs.length})</TabsTrigger>
            </TabsList>

            <TabsContent value="all">
              {isLoading ? (
                <div className="space-y-2">
                  <Skeleton className="h-12 w-full" />
                  <Skeleton className="h-12 w-full" />
                  <Skeleton className="h-12 w-full" />
                </div>
              ) : allJobs?.items.length === 0 ? (
                <div className="flex flex-col items-center py-8">
                  <Activity className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">No jobs yet</p>
                </div>
              ) : (
                <JobsTable
                  jobs={allJobs?.items || []}
                  onCancel={(id) => cancelMutation.mutate(id)}
                  onRetry={(id) => retryMutation.mutate(id)}
                />
              )}
            </TabsContent>

            <TabsContent value="completed">
              {completedJobs.length === 0 ? (
                <div className="flex flex-col items-center py-8">
                  <CheckCircle2 className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">
                    No completed jobs
                  </p>
                </div>
              ) : (
                <JobsTable
                  jobs={completedJobs}
                  onCancel={(id) => cancelMutation.mutate(id)}
                  onRetry={(id) => retryMutation.mutate(id)}
                />
              )}
            </TabsContent>

            <TabsContent value="failed">
              {failedJobs.length === 0 ? (
                <div className="flex flex-col items-center py-8">
                  <XCircle className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">No failed jobs</p>
                </div>
              ) : (
                <JobsTable
                  jobs={failedJobs}
                  onCancel={(id) => cancelMutation.mutate(id)}
                  onRetry={(id) => retryMutation.mutate(id)}
                />
              )}
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>
    </div>
  )
}

interface JobsTableProps {
  jobs: Array<{
    id: string
    job_type: JobType
    status: JobStatus
    progress?: number
    error_message?: string
    created_at: string
    completed_at?: string
  }>
  onCancel: (id: string) => void
  onRetry: (id: string) => void
}

function JobsTable({ jobs, onCancel, onRetry }: JobsTableProps) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Type</TableHead>
          <TableHead>ID</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Progress</TableHead>
          <TableHead>Created</TableHead>
          <TableHead>Completed</TableHead>
          <TableHead className="w-[100px]">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {jobs.map((job) => (
          <TableRow key={job.id}>
            <TableCell className="font-medium">
              {jobTypeLabels[job.job_type]}
            </TableCell>
            <TableCell>
              <IdDisplay id={job.id} />
            </TableCell>
            <TableCell>
              <div className="flex items-center gap-2">
                <StatusIcon status={job.status} />
                <Badge variant={statusColors[job.status]}>{job.status}</Badge>
              </div>
              {job.error_message && (
                <p className="mt-1 text-xs text-red-600 max-w-xs truncate">
                  {job.error_message}
                </p>
              )}
            </TableCell>
            <TableCell>
              {job.progress !== undefined ? (
                <div className="flex items-center gap-2">
                  <Progress value={job.progress} className="h-2 w-16" />
                  <span className="text-sm">{job.progress}%</span>
                </div>
              ) : (
                "-"
              )}
            </TableCell>
            <TableCell>{formatDate(job.created_at)}</TableCell>
            <TableCell>
              {job.completed_at ? formatDate(job.completed_at) : "-"}
            </TableCell>
            <TableCell>
              <div className="flex items-center gap-1">
                {job.status === "running" && (
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => onCancel(job.id)}
                    title="Cancel"
                  >
                    <StopCircle className="h-4 w-4" />
                  </Button>
                )}
                {job.status === "failed" && (
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => onRetry(job.id)}
                    title="Retry"
                  >
                    <RefreshCw className="h-4 w-4" />
                  </Button>
                )}
              </div>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
