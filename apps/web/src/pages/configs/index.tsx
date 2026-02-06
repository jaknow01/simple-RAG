import { useState } from "react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { Link, useNavigate } from "react-router-dom"
import { configsApi } from "@/lib/api"
import type { RAGConfigCreateRequest } from "@/lib/api"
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
import { Plus, Settings, MoreHorizontal, Trash2, Copy, Edit } from "lucide-react"
import { formatDate } from "@/lib/utils"
import { IdDisplay } from "@/components/id-display"

export default function ConfigsPage() {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { toast } = useToast()

  const { data, isLoading } = useQuery({
    queryKey: ["configs"],
    queryFn: () => configsApi.list(0, 100),
  })

  const createMutation = useMutation({
    mutationFn: (data: RAGConfigCreateRequest) => configsApi.create(data),
    onSuccess: (config) => {
      queryClient.invalidateQueries({ queryKey: ["configs"] })
      setOpen(false)
      setName("")
      setDescription("")
      toast({
        title: "Configuration created",
        description: "Your new configuration has been created.",
      })
      navigate(`/configs/${config.id}`)
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const cloneMutation = useMutation({
    mutationFn: ({ id, name }: { id: string; name: string }) =>
      configsApi.clone(id, name),
    onSuccess: (config) => {
      queryClient.invalidateQueries({ queryKey: ["configs"] })
      toast({
        title: "Configuration cloned",
        description: "The configuration has been cloned.",
      })
      navigate(`/configs/${config.id}`)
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
    mutationFn: (id: string) => configsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["configs"] })
      toast({ title: "Configuration deleted" })
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const handleCreate = () => {
    if (!name.trim()) return
    createMutation.mutate({
      name: name.trim(),
      description: description.trim() || undefined,
    })
  }

  const handleClone = (id: string, originalName: string) => {
    const newName = prompt("Enter name for cloned configuration:", `${originalName} (Copy)`)
    if (newName) {
      cloneMutation.mutate({ id, name: newName })
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Configurations</h1>
          <p className="text-muted-foreground">
            Manage RAG configurations for chunking, embedding, and retrieval
          </p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="mr-2 h-4 w-4" />
              New Configuration
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Create Configuration</DialogTitle>
              <DialogDescription>
                Create a new RAG configuration with default settings. You can
                customize it after creation.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label htmlFor="name">Name</Label>
                <Input
                  id="name"
                  placeholder="My Config"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="description">Description (optional)</Label>
                <Textarea
                  id="description"
                  placeholder="Description of the configuration..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setOpen(false)}>
                Cancel
              </Button>
              <Button
                onClick={handleCreate}
                disabled={!name.trim() || createMutation.isPending}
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
            <Settings className="h-12 w-12 text-muted-foreground" />
            <h3 className="mt-4 text-lg font-semibold">No configurations yet</h3>
            <p className="text-muted-foreground">
              Create your first configuration to define RAG parameters.
            </p>
            <Button className="mt-4" onClick={() => setOpen(true)}>
              <Plus className="mr-2 h-4 w-4" />
              Create Configuration
            </Button>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>All Configurations</CardTitle>
            <CardDescription>
              {data?.total} configuration{data?.total !== 1 ? "s" : ""} total
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>ID</TableHead>
                  <TableHead>Chunking</TableHead>
                  <TableHead>Embedding</TableHead>
                  <TableHead>Retrieval</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="w-[100px]">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data?.items.map((config) => (
                  <TableRow key={config.id}>
                    <TableCell>
                      <Link
                        to={`/configs/${config.id}`}
                        className="flex items-center gap-2 font-medium hover:underline"
                      >
                        <Settings className="h-4 w-4 text-muted-foreground" />
                        {config.name}
                      </Link>
                      {config.description && (
                        <p className="text-sm text-muted-foreground">
                          {config.description}
                        </p>
                      )}
                    </TableCell>
                    <TableCell>
                      <IdDisplay id={config.id} />
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline">{config.chunking_strategy}</Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline">{config.embedding_provider}</Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline">{config.retrieval_mode}</Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant={config.is_mutable ? "secondary" : "default"}>
                        {config.is_mutable ? "Mutable" : "Locked"}
                      </Badge>
                    </TableCell>
                    <TableCell>{formatDate(config.created_at)}</TableCell>
                    <TableCell>
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="icon">
                            <MoreHorizontal className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem asChild>
                            <Link to={`/configs/${config.id}`}>
                              <Edit className="mr-2 h-4 w-4" />
                              {config.is_mutable ? "Edit" : "View"}
                            </Link>
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            onClick={() => handleClone(config.id, config.name)}
                          >
                            <Copy className="mr-2 h-4 w-4" />
                            Clone
                          </DropdownMenuItem>
                          {config.is_mutable && (
                            <DropdownMenuItem
                              className="text-destructive"
                              onClick={() => {
                                if (confirm("Delete this configuration?")) {
                                  deleteMutation.mutate(config.id)
                                }
                              }}
                            >
                              <Trash2 className="mr-2 h-4 w-4" />
                              Delete
                            </DropdownMenuItem>
                          )}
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
