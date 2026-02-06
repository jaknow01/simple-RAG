import { useState } from "react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { Link, useNavigate } from "react-router-dom"
import { evaluationsApi, indexesApi } from "@/lib/api"
import type { EvaluationSetCreateRequest, EvaluationStatus, EvaluationQuestion } from "@/lib/api"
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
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
import { IdDisplay } from "@/components/id-display"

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
  const [uploadMode, setUploadMode] = useState<'manual' | 'json-questions' | 'json-qa' | 'rag-dataset'>('manual')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [parsedQAData, setParsedQAData] = useState<{ questions: EvaluationQuestion[] } | null>(null)
  const [ragDatasetFile, setRagDatasetFile] = useState<File | null>(null)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { toast } = useToast()

  const { data, isLoading } = useQuery({
    queryKey: ["evaluations"],
    queryFn: () => evaluationsApi.listSets(0, 100),
  })

  const { data: indexes } = useQuery({
    queryKey: ["indexes"],
    queryFn: () => indexesApi.list(0, 100),
  })

  const readyIndexes = indexes?.items.filter((i) => i.status === "ready") || []

  const createMutation = useMutation({
    mutationFn: (data: EvaluationSetCreateRequest) => evaluationsApi.createSet(data),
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
    mutationFn: (id: string) => evaluationsApi.deleteSet(id),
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
    mutationFn: ({ evalSetId, indexId }: { evalSetId: string; indexId: string }) =>
      evaluationsApi.run({
        evaluation_set_id: evalSetId,
        index_id: indexId,
        async_processing: true,
      }),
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
    setUploadMode('manual')
    setSelectedFile(null)
    setParsedQAData(null)
    setRagDatasetFile(null)
  }

  const handleFileSelect = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return

    if (file.type !== 'application/json') {
      toast({
        title: "Invalid file",
        description: "Please upload a JSON file",
        variant: "destructive",
      })
      return
    }

    setSelectedFile(file)

    try {
      const text = await file.text()
      const data = JSON.parse(text)

      if (uploadMode === 'json-questions') {
        // Validate format: {questions: string[]}
        if (!data.questions || !Array.isArray(data.questions)) {
          throw new Error('Invalid format. Expected {"questions": ["q1", "q2", ...]}')
        }

        // Preview questions
        setQuestions(data.questions.join('\n'))
        toast({
          title: "File loaded",
          description: `Loaded ${data.questions.length} questions`,
        })
      } else if (uploadMode === 'json-qa') {
        // Validate format: {questions: [{question, expected_answer, expected_sources?}]}
        if (!data.questions || !Array.isArray(data.questions)) {
          throw new Error('Invalid format. Expected {"questions": [{"question": "...", "expected_answer": "...", "expected_sources": [...]}]}')
        }

        for (const q of data.questions) {
          if (!q.question || typeof q.question !== 'string') {
            throw new Error('Each question must have a "question" field')
          }
        }

        // Store full Q&A data and preview questions
        setParsedQAData(data)
        setQuestions(data.questions.map((q: EvaluationQuestion) => q.question).join('\n'))
        toast({
          title: "File loaded",
          description: `Loaded ${data.questions.length} questions with expected answers`,
        })
      } else if (uploadMode === 'rag-dataset') {
        // Validate rag_dataset format: {examples: [{query, reference_answer, ...}]}
        if (!data.examples || !Array.isArray(data.examples)) {
          throw new Error('Invalid format. Expected {"examples": [{"query": "...", "reference_answer": "..."}]}')
        }

        for (const example of data.examples) {
          if (!example.query || typeof example.query !== 'string') {
            throw new Error('Each example must have a "query" field')
          }
        }

        // Store the file for backend processing
        setRagDatasetFile(file)
        setQuestions(data.examples.map((ex: any) => ex.query).join('\n'))
        toast({
          title: "File loaded",
          description: `Loaded ${data.examples.length} questions from rag_dataset format`,
        })
      }
    } catch (error) {
      toast({
        title: "Error parsing file",
        description: error instanceof Error ? error.message : "Invalid JSON format",
        variant: "destructive",
      })
      setSelectedFile(null)
    }
  }

  const handleCreate = async () => {
    if (!name.trim() || !indexId || !questions.trim()) return

    // Find the selected index to get its dataset_id
    const selectedIndex = readyIndexes.find(idx => idx.id === indexId)
    if (!selectedIndex) {
      toast({
        title: "Error",
        description: "Selected index not found",
        variant: "destructive",
      })
      return
    }

    // Handle rag-dataset format with file upload
    if (uploadMode === 'rag-dataset' && ragDatasetFile) {
      try {
        const result = await evaluationsApi.uploadJson(
          ragDatasetFile,
          name.trim(),
          selectedIndex.dataset_id,
          description.trim() || undefined,
          {
            created_with_index_id: indexId,
            created_with_index_name: selectedIndex.name,
          }
        )

        queryClient.invalidateQueries({ queryKey: ["evaluations"] })
        setOpen(false)
        resetForm()
        toast({
          title: "Evaluation set created",
          description: "Your new evaluation set has been created from rag_dataset format.",
        })
        navigate(`/evaluations/${result.id}`)
        return
      } catch (error) {
        toast({
          title: "Error",
          description: error instanceof Error ? error.message : "Upload failed",
          variant: "destructive",
        })
        return
      }
    }

    // Handle other formats
    let questionList: EvaluationQuestion[]

    if (uploadMode === 'manual' || uploadMode === 'json-questions') {
      // Questions only (no expected answers)
      questionList = questions
        .split("\n")
        .map((q) => q.trim())
        .filter((q) => q.length > 0)
        .map((question) => ({
          question,
          expected_sources: [],
          expected_answer: undefined,
        }))
    } else if (uploadMode === 'json-qa' && parsedQAData) {
      // Questions with expected answers from parsed file
      questionList = parsedQAData.questions.map(q => ({
        question: q.question,
        expected_sources: q.expected_sources || [],
        expected_answer: q.expected_answer,
      }))
    } else {
      toast({
        title: "Error",
        description: "Please upload a valid JSON file",
        variant: "destructive",
      })
      return
    }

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
      dataset_id: selectedIndex.dataset_id,
      questions: questionList,
      metadata: {
        created_with_index_id: indexId,
        created_with_index_name: selectedIndex.name,
      },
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
          <DialogContent className="max-w-2xl">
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
                <Label>Questions Input Method</Label>
                <Tabs value={uploadMode} onValueChange={(v) => setUploadMode(v as typeof uploadMode)}>
                  <TabsList className="grid w-full grid-cols-4">
                    <TabsTrigger value="manual">Manual Entry</TabsTrigger>
                    <TabsTrigger value="json-questions">Upload Questions</TabsTrigger>
                    <TabsTrigger value="json-qa">Upload Q&A</TabsTrigger>
                    <TabsTrigger value="rag-dataset">RAG Dataset</TabsTrigger>
                  </TabsList>

                  <TabsContent value="manual" className="space-y-2">
                    <Textarea
                      id="questions"
                      placeholder="What is the main topic of the document?&#10;How does the system handle errors?&#10;What are the key features?"
                      value={questions}
                      onChange={(e) => setQuestions(e.target.value)}
                      rows={6}
                    />
                    <p className="text-xs text-muted-foreground">
                      Enter each question on a new line. No expected answers needed for retrieval-only testing.
                    </p>
                  </TabsContent>

                  <TabsContent value="json-questions" className="space-y-2">
                    <Input type="file" accept=".json" onChange={handleFileSelect} />
                    <p className="text-xs text-muted-foreground">
                      Upload JSON file with format: <code className="bg-muted px-1 rounded">{"{"}"questions": ["question 1", "question 2", ...]{"}"}</code>
                    </p>
                    {selectedFile && (
                      <div className="mt-2 p-2 bg-muted rounded text-xs">
                        <p className="font-medium">File: {selectedFile.name}</p>
                        <p className="text-muted-foreground">Questions loaded: {questions.split('\n').filter(q => q.trim()).length}</p>
                      </div>
                    )}
                  </TabsContent>

                  <TabsContent value="json-qa" className="space-y-2">
                    <Input type="file" accept=".json" onChange={handleFileSelect} />
                    <p className="text-xs text-muted-foreground">
                      Upload JSON with questions and expected answers for answer quality evaluation.
                    </p>
                    <p className="text-xs text-muted-foreground">
                      Format: <code className="bg-muted px-1 rounded">{"{"}"questions": [{"{"}question": "...", "expected_answer": "...", "expected_sources": [...]{"}"}, ...]{"}"}</code>
                    </p>
                    {selectedFile && parsedQAData && (
                      <div className="mt-2 p-2 bg-muted rounded text-xs">
                        <p className="font-medium">File: {selectedFile.name}</p>
                        <p className="text-muted-foreground">Questions with answers: {parsedQAData.questions.length}</p>
                      </div>
                    )}
                  </TabsContent>

                  <TabsContent value="rag-dataset" className="space-y-2">
                    <Input type="file" accept=".json" onChange={handleFileSelect} />
                    <p className="text-xs text-muted-foreground">
                      Upload RAG evaluation dataset in the format used by research papers and benchmarks.
                    </p>
                    <p className="text-xs text-muted-foreground">
                      Format: <code className="bg-muted px-1 rounded">{"{"}"examples": [{"{"}query": "...", "reference_answer": "...", "reference_contexts": [...]{"}"}, ...]{"}"}</code>
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      Source documents are automatically extracted from reference answers.
                    </p>
                    {ragDatasetFile && (
                      <div className="mt-2 p-2 bg-muted rounded text-xs">
                        <p className="font-medium">File: {ragDatasetFile.name}</p>
                        <p className="text-muted-foreground">Questions loaded: {questions.split('\n').filter(q => q.trim()).length}</p>
                        <p className="text-xs text-amber-600 mt-1">
                          Note: File will be processed on the server with automatic source extraction
                        </p>
                      </div>
                    )}
                  </TabsContent>
                </Tabs>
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
                  <TableHead>ID</TableHead>
                  <TableHead>Target Index</TableHead>
                  <TableHead>Questions</TableHead>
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
                    <TableCell>
                      <IdDisplay id={evalSet.id} />
                    </TableCell>
                    <TableCell>
                      {evalSet.metadata?.created_with_index_name || "-"}
                    </TableCell>
                    <TableCell>{evalSet.question_count}</TableCell>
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
                          {evalSet.metadata?.created_with_index_id && (
                            <DropdownMenuItem
                              onClick={() =>
                                runMutation.mutate({
                                  evalSetId: evalSet.id,
                                  indexId: evalSet.metadata.created_with_index_id,
                                })
                              }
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
