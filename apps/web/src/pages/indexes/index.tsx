import { useState } from "react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { Link, useNavigate } from "react-router-dom"
import { indexesApi, datasetsApi, configsApi } from "@/lib/api"
import type { IndexCreateRequest, IndexStatus } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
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
import { Skeleton } from "@/components/ui/skeleton"
import { useToast } from "@/hooks/use-toast"
import { Plus, Layers, MoreHorizontal, Trash2, Play, Search } from "lucide-react"
import { formatDate } from "@/lib/utils"
import { IdDisplay } from "@/components/id-display"

const statusColors: Record<IndexStatus, "default" | "secondary" | "success" | "destructive" | "warning"> = {
  pending: "secondary",
  building: "warning",
  ready: "success",
  failed: "destructive",
}

export default function IndexesPage() {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const [datasetId, setDatasetId] = useState("")
  const [configId, setConfigId] = useState("")
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { toast } = useToast()

  const { data, isLoading } = useQuery({
    queryKey: ["indexes"],
    queryFn: () => indexesApi.list(0, 100),
  })

  const { data: datasets } = useQuery({
    queryKey: ["datasets"],
    queryFn: () => datasetsApi.list(0, 100),
  })

  const { data: configs } = useQuery({
    queryKey: ["configs"],
    queryFn: () => configsApi.list(0, 100),
  })

  const createMutation = useMutation({
    mutationFn: (data: IndexCreateRequest) => indexesApi.create(data),
    onSuccess: (index) => {
      queryClient.invalidateQueries({ queryKey: ["indexes"] })
      setOpen(false)
      resetForm()
      toast({
        title: "Index created",
        description: "Your new index has been created.",
      })
      navigate(`/indexes/${index.id}`)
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
    mutationFn: (id: string) => indexesApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["indexes"] })
      toast({ title: "Index deleted" })
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const buildMutation = useMutation({
    mutationFn: (id: string) => indexesApi.build(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["indexes"] })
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

  const resetForm = () => {
    setName("")
    setDescription("")
    setDatasetId("")
    setConfigId("")
  }

  const handleCreate = () => {
    if (!name.trim() || !datasetId || !configId) return
    createMutation.mutate({
      name: name.trim(),
      description: description.trim() || undefined,
      dataset_id: datasetId,
      config_id: configId,
    })
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Indexes</h1>
          <p className="text-muted-foreground">
            Manage vector indexes for RAG retrieval
          </p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="mr-2 h-4 w-4" />
              New Index
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Create Index</DialogTitle>
              <DialogDescription>
                Create a new vector index from a dataset and configuration.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label htmlFor="name">Name</Label>
                <Input
                  id="name"
                  placeholder="My Index"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="description">Description (optional)</Label>
                <Textarea
                  id="description"
                  placeholder="Description of the index..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="dataset">Dataset</Label>
                <Select value={datasetId} onValueChange={setDatasetId}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select a dataset" />
                  </SelectTrigger>
                  <SelectContent>
                    {datasets?.items.map((dataset) => (
                      <SelectItem key={dataset.id} value={dataset.id}>
                        {dataset.name} ({dataset.document_count} docs)
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="config">Configuration</Label>
                <Select value={configId} onValueChange={setConfigId}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select a configuration" />
                  </SelectTrigger>
                  <SelectContent>
                    {configs?.items.map((config) => (
                      <SelectItem key={config.id} value={config.id}>
                        {config.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setOpen(false)}>
                Cancel
              </Button>
              <Button
                onClick={handleCreate}
                disabled={
                  !name.trim() ||
                  !datasetId ||
                  !configId ||
                  createMutation.isPending
                }
              >
                {createMutation.isPending ? "Creating..." : "Create"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      {isLoading ? (
        <Card>
          <CardContent className="p-6">
            <div className="space-y-4">
              <Skeleton className="h-12 w-full" />
              <Skeleton className="h-12 w-full" />
              <Skeleton className="h-12 w-full" />
            </div>
          </CardContent>
        </Card>
      ) : data?.items.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Layers className="h-12 w-12 text-muted-foreground" />
            <h3 className="mt-4 text-lg font-semibold">No indexes yet</h3>
            <p className="text-muted-foreground">
              Create your first index to start querying.
            </p>
            <Button className="mt-4" onClick={() => setOpen(true)}>
              <Plus className="mr-2 h-4 w-4" />
              Create Index
            </Button>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>All Indexes</CardTitle>
            <CardDescription>
              {data?.total} index{data?.total !== 1 ? "es" : ""} total
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>ID</TableHead>
                  <TableHead>Dataset</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Chunks</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="w-[100px]">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data?.items.map((index) => (
                  <TableRow key={index.id}>
                    <TableCell>
                      <Link
                        to={`/indexes/${index.id}`}
                        className="flex items-center gap-2 font-medium hover:underline"
                      >
                        <Layers className="h-4 w-4 text-muted-foreground" />
                        {index.name}
                      </Link>
                      {index.description && (
                        <p className="text-sm text-muted-foreground">
                          {index.description}
                        </p>
                      )}
                    </TableCell>
                    <TableCell>
                      <IdDisplay id={index.id} />
                    </TableCell>
                    <TableCell>{index.dataset_name}</TableCell>
                    <TableCell>
                      <Badge variant={statusColors[index.status]}>
                        {index.status}
                      </Badge>
                    </TableCell>
                    <TableCell>{index.chunk_count}</TableCell>
                    <TableCell>{formatDate(index.created_at)}</TableCell>
                    <TableCell>
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="icon">
                            <MoreHorizontal className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem asChild>
                            <Link to={`/indexes/${index.id}`}>
                              <Search className="mr-2 h-4 w-4" />
                              View
                            </Link>
                          </DropdownMenuItem>
                          {index.status === "pending" && (
                            <DropdownMenuItem
                              onClick={() => buildMutation.mutate(index.id)}
                            >
                              <Play className="mr-2 h-4 w-4" />
                              Build
                            </DropdownMenuItem>
                          )}
                          <DropdownMenuItem
                            className="text-destructive"
                            onClick={() => {
                              if (confirm("Delete this index?")) {
                                deleteMutation.mutate(index.id)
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
          </CardContent>
        </Card>
      )}
    </div>
  )
}
