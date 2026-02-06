import { useCallback, useState } from "react"
import { useParams, useNavigate, Link } from "react-router-dom"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { datasetsApi, documentsApi, indexesApi } from "@/lib/api"
import type { DocumentStatus } from "@/lib/api"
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Skeleton } from "@/components/ui/skeleton"
import { Progress } from "@/components/ui/progress"
import { useToast } from "@/hooks/use-toast"
import {
  ArrowLeft,
  Upload,
  FileText,
  MoreHorizontal,
  Trash2,
  Play,
  Layers,
  RefreshCw,
} from "lucide-react"
import { formatBytes, formatDate } from "@/lib/utils"
import { IdDisplay } from "@/components/id-display"

const statusColors: Record<DocumentStatus, "default" | "secondary" | "success" | "destructive" | "warning"> = {
  pending: "secondary",
  processing: "warning",
  ready: "success",
  failed: "destructive",
}

export default function DatasetDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  const { data: dataset, isLoading: loadingDataset } = useQuery({
    queryKey: ["datasets", id],
    queryFn: () => datasetsApi.get(id!),
    enabled: !!id,
  })

  const { data: documents, isLoading: loadingDocuments } = useQuery({
    queryKey: ["documents", id],
    queryFn: () => documentsApi.listByDataset(id!, 0, 100),
    enabled: !!id,
    refetchInterval: 5000, // Refresh every 5 seconds for status updates
  })

  const { data: indexes } = useQuery({
    queryKey: ["indexes", "dataset", id],
    queryFn: () => indexesApi.list(0, 100, id),
    enabled: !!id,
  })

  const deleteMutation = useMutation({
    mutationFn: () => datasetsApi.delete(id!),
    onSuccess: () => {
      toast({ title: "Dataset deleted" })
      navigate("/datasets")
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const deleteDocMutation = useMutation({
    mutationFn: (docId: string) => documentsApi.delete(docId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents", id] })
      queryClient.invalidateQueries({ queryKey: ["datasets", id] })
      toast({ title: "Document deleted" })
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const parseMutation = useMutation({
    mutationFn: (docId: string) => documentsApi.parse(docId, { async_processing: true }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents", id] })
      toast({ title: "Parsing started" })
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const handleFileUpload = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0 || !id) return

      setUploading(true)
      setUploadProgress(0)

      const total = files.length
      let completed = 0

      for (const file of Array.from(files)) {
        try {
          await documentsApi.upload(id, file)
          completed++
          setUploadProgress(Math.round((completed / total) * 100))
        } catch (error) {
          toast({
            title: "Upload failed",
            description: `Failed to upload ${file.name}`,
            variant: "destructive",
          })
        }
      }

      setUploading(false)
      setUploadProgress(0)
      queryClient.invalidateQueries({ queryKey: ["documents", id] })
      queryClient.invalidateQueries({ queryKey: ["datasets", id] })
      toast({
        title: "Upload complete",
        description: `${completed} file(s) uploaded successfully`,
      })
    },
    [id, queryClient, toast]
  )

  const parseAllPending = async () => {
    const pendingDocs = documents?.items.filter((d) => d.status === "pending") || []
    for (const doc of pendingDocs) {
      await parseMutation.mutateAsync(doc.id)
    }
  }

  if (loadingDataset) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-48" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (!dataset) {
    return (
      <div className="flex flex-col items-center justify-center py-12">
        <h2 className="text-xl font-semibold">Dataset not found</h2>
        <Button asChild className="mt-4">
          <Link to="/datasets">Back to Datasets</Link>
        </Button>
      </div>
    )
  }

  const pendingCount = documents?.items.filter((d) => d.status === "pending").length || 0
  const readyCount = documents?.items.filter((d) => d.status === "ready").length || 0

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link to="/datasets">
              <ArrowLeft className="h-4 w-4" />
            </Link>
          </Button>
          <div>
            <h1 className="text-3xl font-bold">{dataset.name}</h1>
            {dataset.description && (
              <p className="text-muted-foreground">{dataset.description}</p>
            )}
            <div className="mt-1">
              <IdDisplay id={dataset.id} truncateLength={12} />
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button asChild variant="outline">
            <Link to="/indexes">
              <Layers className="mr-2 h-4 w-4" />
              Create Index
            </Link>
          </Button>
          <Button
            variant="destructive"
            onClick={() => {
              if (confirm("Are you sure you want to delete this dataset?")) {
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
            <CardTitle className="text-sm font-medium">Documents</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dataset.document_count}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Size</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {formatBytes(dataset.total_size_bytes)}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Ready</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">{readyCount}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Indexes</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{indexes?.total || 0}</div>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="documents">
        <TabsList>
          <TabsTrigger value="documents">Documents</TabsTrigger>
          <TabsTrigger value="indexes">Indexes ({indexes?.total || 0})</TabsTrigger>
        </TabsList>

        <TabsContent value="documents" className="space-y-4">
          {/* Upload Area */}
          <Card>
            <CardHeader>
              <CardTitle>Upload Documents</CardTitle>
              <CardDescription>
                Upload PDF, TXT, CSV, JSON, or other document files
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex items-center gap-4">
                  <Input
                    type="file"
                    multiple
                    accept=".pdf,.txt,.md,.csv,.json,.html,.docx"
                    onChange={(e) => handleFileUpload(e.target.files)}
                    disabled={uploading}
                    className="max-w-md"
                  />
                  {pendingCount > 0 && (
                    <Button onClick={parseAllPending} variant="outline">
                      <Play className="mr-2 h-4 w-4" />
                      Parse All Pending ({pendingCount})
                    </Button>
                  )}
                </div>
                {uploading && (
                  <div className="space-y-2">
                    <Progress value={uploadProgress} />
                    <p className="text-sm text-muted-foreground">
                      Uploading... {uploadProgress}%
                    </p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Documents List */}
          <Card>
            <CardHeader>
              <CardTitle>Documents</CardTitle>
              <CardDescription>
                {documents?.total} document{documents?.total !== 1 ? "s" : ""} in this
                dataset
              </CardDescription>
            </CardHeader>
            <CardContent>
              {loadingDocuments ? (
                <div className="space-y-2">
                  <Skeleton className="h-12 w-full" />
                  <Skeleton className="h-12 w-full" />
                </div>
              ) : documents?.items.length === 0 ? (
                <div className="flex flex-col items-center py-8">
                  <FileText className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">No documents yet</p>
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Filename</TableHead>
                      <TableHead>Type</TableHead>
                      <TableHead>Size</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Created</TableHead>
                      <TableHead className="w-[100px]">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {documents?.items.map((doc) => (
                      <TableRow key={doc.id}>
                        <TableCell className="font-medium">{doc.filename}</TableCell>
                        <TableCell>
                          <Badge variant="outline">{doc.document_type}</Badge>
                        </TableCell>
                        <TableCell>{formatBytes(doc.size_bytes)}</TableCell>
                        <TableCell>
                          <Badge variant={statusColors[doc.status]}>
                            {doc.status}
                          </Badge>
                        </TableCell>
                        <TableCell>{formatDate(doc.created_at)}</TableCell>
                        <TableCell>
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="icon">
                                <MoreHorizontal className="h-4 w-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              {doc.status === "pending" && (
                                <DropdownMenuItem
                                  onClick={() => parseMutation.mutate(doc.id)}
                                >
                                  <Play className="mr-2 h-4 w-4" />
                                  Parse
                                </DropdownMenuItem>
                              )}
                              {doc.status === "failed" && (
                                <DropdownMenuItem
                                  onClick={() => parseMutation.mutate(doc.id)}
                                >
                                  <RefreshCw className="mr-2 h-4 w-4" />
                                  Retry Parse
                                </DropdownMenuItem>
                              )}
                              <DropdownMenuItem
                                className="text-destructive"
                                onClick={() => {
                                  if (confirm("Delete this document?")) {
                                    deleteDocMutation.mutate(doc.id)
                                  }
                                }}
                              >
                                <Trash2 className="mr-2 h-4 w-4" />
                                Delete
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="indexes">
          <Card>
            <CardHeader>
              <CardTitle>Indexes</CardTitle>
              <CardDescription>
                Vector indexes built from this dataset
              </CardDescription>
            </CardHeader>
            <CardContent>
              {indexes?.items.length === 0 ? (
                <div className="flex flex-col items-center py-8">
                  <Layers className="h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-muted-foreground">
                    No indexes yet. Create one to start querying.
                  </p>
                  <Button asChild className="mt-4">
                    <Link to="/indexes">Create Index</Link>
                  </Button>
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Name</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Chunks</TableHead>
                      <TableHead>Created</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {indexes?.items.map((index) => (
                      <TableRow key={index.id}>
                        <TableCell>
                          <Link
                            to={`/indexes/${index.id}`}
                            className="font-medium hover:underline"
                          >
                            {index.name}
                          </Link>
                        </TableCell>
                        <TableCell>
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
                        </TableCell>
                        <TableCell>{index.chunk_count}</TableCell>
                        <TableCell>{formatDate(index.created_at)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
