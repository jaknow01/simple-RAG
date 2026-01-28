import { useQuery } from "@tanstack/react-query"
import { Link } from "react-router-dom"
import { datasetsApi, configsApi, indexesApi, jobsApi } from "@/lib/api"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Database,
  Settings,
  Layers,
  Activity,
  Plus,
  ArrowRight,
} from "lucide-react"
import { formatDate } from "@/lib/utils"

export default function DashboardPage() {
  const { data: datasets, isLoading: loadingDatasets } = useQuery({
    queryKey: ["datasets"],
    queryFn: () => datasetsApi.list(0, 5),
  })

  const { data: configs, isLoading: loadingConfigs } = useQuery({
    queryKey: ["configs"],
    queryFn: () => configsApi.list(0, 5),
  })

  const { data: indexes, isLoading: loadingIndexes } = useQuery({
    queryKey: ["indexes"],
    queryFn: () => indexesApi.list(0, 5),
  })

  const { data: runningJobs } = useQuery({
    queryKey: ["jobs", "running"],
    queryFn: jobsApi.listRunning,
    refetchInterval: 5000,
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">
          Overview of your RAG experimentation platform
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Datasets</CardTitle>
            <Database className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {loadingDatasets ? (
              <Skeleton className="h-8 w-16" />
            ) : (
              <div className="text-2xl font-bold">{datasets?.total || 0}</div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Configurations</CardTitle>
            <Settings className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {loadingConfigs ? (
              <Skeleton className="h-8 w-16" />
            ) : (
              <div className="text-2xl font-bold">{configs?.total || 0}</div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Indexes</CardTitle>
            <Layers className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {loadingIndexes ? (
              <Skeleton className="h-8 w-16" />
            ) : (
              <div className="text-2xl font-bold">{indexes?.total || 0}</div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Running Jobs</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{runningJobs?.length || 0}</div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Quick Actions</CardTitle>
            <CardDescription>Common tasks to get started</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            <Button asChild className="w-full justify-start" variant="outline">
              <Link to="/datasets">
                <Plus className="mr-2 h-4 w-4" />
                Create Dataset
              </Link>
            </Button>
            <Button asChild className="w-full justify-start" variant="outline">
              <Link to="/configs">
                <Plus className="mr-2 h-4 w-4" />
                New Configuration
              </Link>
            </Button>
            <Button asChild className="w-full justify-start" variant="outline">
              <Link to="/chat">
                <ArrowRight className="mr-2 h-4 w-4" />
                Start Chatting
              </Link>
            </Button>
          </CardContent>
        </Card>

        {/* Recent Datasets */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-lg">Recent Datasets</CardTitle>
              <CardDescription>Latest document collections</CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link to="/datasets">View all</Link>
            </Button>
          </CardHeader>
          <CardContent>
            {loadingDatasets ? (
              <div className="space-y-2">
                <Skeleton className="h-12 w-full" />
                <Skeleton className="h-12 w-full" />
              </div>
            ) : datasets?.items.length ? (
              <div className="space-y-2">
                {datasets.items.slice(0, 3).map((dataset) => (
                  <Link
                    key={dataset.id}
                    to={`/datasets/${dataset.id}`}
                    className="block rounded-lg border p-3 transition-colors hover:bg-accent"
                  >
                    <div className="font-medium">{dataset.name}</div>
                    <div className="text-sm text-muted-foreground">
                      {dataset.document_count} documents
                    </div>
                  </Link>
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">No datasets yet</p>
            )}
          </CardContent>
        </Card>

        {/* Recent Indexes */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-lg">Recent Indexes</CardTitle>
              <CardDescription>Latest vector indexes</CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link to="/indexes">View all</Link>
            </Button>
          </CardHeader>
          <CardContent>
            {loadingIndexes ? (
              <div className="space-y-2">
                <Skeleton className="h-12 w-full" />
                <Skeleton className="h-12 w-full" />
              </div>
            ) : indexes?.items.length ? (
              <div className="space-y-2">
                {indexes.items.slice(0, 3).map((index) => (
                  <Link
                    key={index.id}
                    to={`/indexes/${index.id}`}
                    className="block rounded-lg border p-3 transition-colors hover:bg-accent"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{index.name}</span>
                      <Badge
                        variant={
                          index.status === "ready"
                            ? "success"
                            : index.status === "building"
                            ? "warning"
                            : index.status === "failed"
                            ? "destructive"
                            : "secondary"
                        }
                      >
                        {index.status}
                      </Badge>
                    </div>
                    <div className="text-sm text-muted-foreground">
                      {index.chunk_count} chunks
                    </div>
                  </Link>
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">No indexes yet</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Running Jobs */}
      {runningJobs && runningJobs.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Running Jobs</CardTitle>
            <CardDescription>Currently executing background tasks</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {runningJobs.map((job) => (
                <div
                  key={job.id}
                  className="flex items-center justify-between rounded-lg border p-3"
                >
                  <div>
                    <div className="font-medium capitalize">
                      {job.job_type.replace("_", " ")}
                    </div>
                    <div className="text-sm text-muted-foreground">
                      Started {formatDate(job.created_at)}
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-right">
                      <div className="text-sm font-medium">{job.progress}%</div>
                    </div>
                    <Badge variant="warning">Running</Badge>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
