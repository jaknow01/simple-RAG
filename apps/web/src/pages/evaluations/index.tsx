import { useState } from "react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { Link, useNavigate } from "react-router-dom"
import { evaluationsApi, indexesApi } from "@/lib/api"
import type { EvaluationSetCreateRequest, EvaluationStatus } from "@/lib/api"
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
import {
  Plus,
  ClipboardCheck,
  MoreHorizontal,
  Trash2,
  Play,
  Eye,
} from "lucide-react"
import { formatDate } from "@/lib/utils"

const statusColors: Record<EvaluationStatus, "default" | "secondary" | "success" | "destructive" | "warning"> = {
  pending: "secondary",
  running: "warning",
  completed: "success",
  failed: "destructive",
}

export default function EvaluationsPage() {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const [indexId, setIndexId] = useState("")
  const [questions, setQuestions] = useState("")
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { toast } = useToast()

  const { data, isLoading } = useQuery({
    queryKey: ["evaluations"],
    queryFn: () => evaluationsApi.list(0, 100),
  })

  const { data: indexes } = useQuery({
    queryKey: ["indexes"],
    queryFn: () => indexesApi.list(0, 100),
  })

  const readyIndexes = indexes?.items.filter((i) => i.status === "ready") || []

  const createMutation = useMutation({
    mutationFn: (data: EvaluationSetCreateRequest) => evaluationsApi.create(data),
    onSuccess: (evalSet) => {
      queryClient.invalidateQueries({ queryKey: ["evaluations"] })
      setOpen(false)
      resetForm()
      toast({
        title: "Evaluation set created",
        description: "Your new evaluation set has been created.",
      })
      navigate(`/evaluations/${evalSet.id}`)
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
    mutationFn: (id: string) => evaluationsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["evaluations"] })
      toast({ title: "Evaluation set deleted" })
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const runMutation = useMutation({
    mutationFn: (id: string) => evaluationsApi.run(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["evaluations"] })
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

  const resetForm = () => {
    setName("")
    setDescription("")
    setIndexId("")
    setQuestions("")
  }

  const handleCreate = () => {
    if (!name.trim() || !indexId || !questions.trim()) return

    // Parse questions (one per line)
    const questionList = questions
      .split("\n")
      .map((q) => q.trim())
      .filter((q) => q.length > 0)
      .map((question) => ({
        question,
        expected_answer: undefined,
        expected_chunks: undefined,
      }))

    if (questionList.length === 0) {
      toast({
        title: "Error",
        description: "Please enter at least one question.",
        variant: "destructive",
      })
      return
    }

    createMutation.mutate({
      name: name.trim(),
      description: description.trim() || undefined,
      index_id: indexId,
      questions: questionList,
    })
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Evaluations</h1>
          <p className="text-muted-foreground">
            Create and run evaluation sets to measure RAG quality
          </p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="mr-2 h-4 w-4" />
              New Evaluation
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-lg">
            <DialogHeader>
              <DialogTitle>Create Evaluation Set</DialogTitle>
              <DialogDescription>
                Create a set of test questions to evaluate RAG performance.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label htmlFor="name">Name</Label>
                <Input
                  id="name"
                  placeholder="My Evaluation"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="description">Description (optional)</Label>
                <Textarea
                  id="description"
                  placeholder="Description of the evaluation..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="index">Target Index</Label>
                <Select value={indexId} onValueChange={setIndexId}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select an index" />
                  </SelectTrigger>
                  <SelectContent>
                    {readyIndexes.map((index) => (
                      <SelectItem key={index.id} value={index.id}>
                        {index.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="questions">Questions (one per line)</Label>
                <Textarea
                  id="questions"
                  placeholder="What is the main topic of the document?&#10;How does the system handle errors?&#10;What are the key features?"
                  value={questions}
                  onChange={(e) => setQuestions(e.target.value)}
                  rows={6}
                />
                <p className="text-xs text-muted-foreground">
                  Enter each question on a new line
                </p>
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
                  !indexId ||
                  !questions.trim() ||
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
            <ClipboardCheck className="h-12 w-12 text-muted-foreground" />
            <h3 className="mt-4 text-lg font-semibold">No evaluations yet</h3>
            <p className="text-muted-foreground">
              Create an evaluation set to measure RAG quality.
            </p>
            <Button className="mt-4" onClick={() => setOpen(true)}>
              <Plus className="mr-2 h-4 w-4" />
              Create Evaluation
            </Button>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>All Evaluations</CardTitle>
            <CardDescription>
              {data?.total} evaluation{data?.total !== 1 ? "s" : ""} total
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Index</TableHead>
                  <TableHead>Questions</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Avg Score</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="w-[100px]">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data?.items.map((evalSet) => (
                  <TableRow key={evalSet.id}>
                    <TableCell>
                      <Link
                        to={`/evaluations/${evalSet.id}`}
                        className="flex items-center gap-2 font-medium hover:underline"
                      >
                        <ClipboardCheck className="h-4 w-4 text-muted-foreground" />
                        {evalSet.name}
                      </Link>
                      {evalSet.description && (
                        <p className="text-sm text-muted-foreground">
                          {evalSet.description}
                        </p>
                      )}
                    </TableCell>
                    <TableCell>{evalSet.index_name}</TableCell>
                    <TableCell>{evalSet.question_count}</TableCell>
                    <TableCell>
                      <Badge variant={statusColors[evalSet.status]}>
                        {evalSet.status}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {evalSet.average_score !== null
                        ? `${(evalSet.average_score * 100).toFixed(1)}%`
                        : "-"}
                    </TableCell>
                    <TableCell>{formatDate(evalSet.created_at)}</TableCell>
                    <TableCell>
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="icon">
                            <MoreHorizontal className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem asChild>
                            <Link to={`/evaluations/${evalSet.id}`}>
                              <Eye className="mr-2 h-4 w-4" />
                              View
                            </Link>
                          </DropdownMenuItem>
                          {evalSet.status === "pending" && (
                            <DropdownMenuItem
                              onClick={() => runMutation.mutate(evalSet.id)}
                            >
                              <Play className="mr-2 h-4 w-4" />
                              Run
                            </DropdownMenuItem>
                          )}
                          <DropdownMenuItem
                            className="text-destructive"
                            onClick={() => {
                              if (confirm("Delete this evaluation set?")) {
                                deleteMutation.mutate(evalSet.id)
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
