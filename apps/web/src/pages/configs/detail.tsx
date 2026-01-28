import { useParams, Link, useNavigate } from "react-router-dom"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { useForm } from "react-hook-form"
import { configsApi } from "@/lib/api"
import type { RAGConfigUpdateRequest, ChunkingStrategy, EmbeddingProvider, RetrievalMode, LLMProvider } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Switch } from "@/components/ui/switch"
import { Slider } from "@/components/ui/slider"
import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Skeleton } from "@/components/ui/skeleton"
import { Separator } from "@/components/ui/separator"
import { useToast } from "@/hooks/use-toast"
import { ArrowLeft, Save, Lock } from "lucide-react"

export default function ConfigDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { toast } = useToast()

  const { data: config, isLoading } = useQuery({
    queryKey: ["configs", id],
    queryFn: () => configsApi.get(id!),
    enabled: !!id,
  })

  const { data: defaults } = useQuery({
    queryKey: ["configs", "defaults"],
    queryFn: configsApi.getDefaults,
  })

  const form = useForm<RAGConfigUpdateRequest>()

  const updateMutation = useMutation({
    mutationFn: (data: RAGConfigUpdateRequest) => configsApi.update(id!, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["configs", id] })
      queryClient.invalidateQueries({ queryKey: ["configs"] })
      toast({
        title: "Configuration saved",
        description: "Your changes have been saved.",
      })
    },
    onError: (error) => {
      toast({
        title: "Error",
        description: error.message,
        variant: "destructive",
      })
    },
  })

  const handleSave = () => {
    if (!config) return

    const data: RAGConfigUpdateRequest = {
      name: (document.getElementById("name") as HTMLInputElement)?.value || config.name,
      description: (document.getElementById("description") as HTMLTextAreaElement)?.value,
      chunking: {
        strategy: (document.getElementById("chunking-strategy") as HTMLSelectElement)?.value as ChunkingStrategy || config.chunking.strategy,
        chunk_size: parseInt((document.getElementById("chunk-size") as HTMLInputElement)?.value) || config.chunking.chunk_size,
        chunk_overlap: parseInt((document.getElementById("chunk-overlap") as HTMLInputElement)?.value) || config.chunking.chunk_overlap,
      },
      embedding: {
        provider: (document.getElementById("embedding-provider") as HTMLSelectElement)?.value as EmbeddingProvider || config.embedding.provider,
        model_name: (document.getElementById("embedding-model") as HTMLInputElement)?.value || config.embedding.model_name,
        batch_size: parseInt((document.getElementById("embedding-batch") as HTMLInputElement)?.value) || config.embedding.batch_size,
      },
      retrieval: {
        mode: (document.getElementById("retrieval-mode") as HTMLSelectElement)?.value as RetrievalMode || config.retrieval.mode,
        top_k: parseInt((document.getElementById("top-k") as HTMLInputElement)?.value) || config.retrieval.top_k,
        alpha: parseFloat((document.getElementById("alpha") as HTMLInputElement)?.value) || config.retrieval.alpha,
        enable_rerank: (document.getElementById("enable-rerank") as HTMLInputElement)?.checked ?? config.retrieval.enable_rerank,
      },
      llm: {
        provider: (document.getElementById("llm-provider") as HTMLSelectElement)?.value as LLMProvider || config.llm.provider,
        model_name: (document.getElementById("llm-model") as HTMLInputElement)?.value || config.llm.model_name,
        temperature: parseFloat((document.getElementById("temperature") as HTMLInputElement)?.value) || config.llm.temperature,
        max_tokens: parseInt((document.getElementById("max-tokens") as HTMLInputElement)?.value) || config.llm.max_tokens,
      },
    }

    updateMutation.mutate(data)
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-48" />
        <Skeleton className="h-96 w-full" />
      </div>
    )
  }

  if (!config) {
    return (
      <div className="flex flex-col items-center justify-center py-12">
        <h2 className="text-xl font-semibold">Configuration not found</h2>
        <Button asChild className="mt-4">
          <Link to="/configs">Back to Configurations</Link>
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
            <Link to="/configs">
              <ArrowLeft className="h-4 w-4" />
            </Link>
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-3xl font-bold">{config.name}</h1>
              {!config.is_mutable && (
                <Badge variant="secondary">
                  <Lock className="mr-1 h-3 w-3" />
                  Locked
                </Badge>
              )}
            </div>
            {config.description && (
              <p className="text-muted-foreground">{config.description}</p>
            )}
          </div>
        </div>
        {config.is_mutable && (
          <Button onClick={handleSave} disabled={updateMutation.isPending}>
            <Save className="mr-2 h-4 w-4" />
            {updateMutation.isPending ? "Saving..." : "Save Changes"}
          </Button>
        )}
      </div>

      {!config.is_mutable && (
        <Card className="border-amber-200 bg-amber-50">
          <CardContent className="py-4">
            <p className="text-sm text-amber-800">
              This configuration is locked because it's used in an index. Clone it
              to create an editable copy.
            </p>
          </CardContent>
        </Card>
      )}

      <Tabs defaultValue="general">
        <TabsList>
          <TabsTrigger value="general">General</TabsTrigger>
          <TabsTrigger value="chunking">Chunking</TabsTrigger>
          <TabsTrigger value="embedding">Embedding</TabsTrigger>
          <TabsTrigger value="retrieval">Retrieval</TabsTrigger>
          <TabsTrigger value="llm">LLM</TabsTrigger>
        </TabsList>

        <TabsContent value="general">
          <Card>
            <CardHeader>
              <CardTitle>General Settings</CardTitle>
              <CardDescription>Basic configuration information</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name">Name</Label>
                <Input
                  id="name"
                  defaultValue={config.name}
                  disabled={!config.is_mutable}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="description">Description</Label>
                <Textarea
                  id="description"
                  defaultValue={config.description || ""}
                  disabled={!config.is_mutable}
                />
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="chunking">
          <Card>
            <CardHeader>
              <CardTitle>Chunking Settings</CardTitle>
              <CardDescription>Configure how documents are split into chunks</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-2">
                <Label htmlFor="chunking-strategy">Strategy</Label>
                <Select
                  defaultValue={config.chunking.strategy}
                  disabled={!config.is_mutable}
                >
                  <SelectTrigger id="chunking-strategy">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="token">Token-based</SelectItem>
                    <SelectItem value="sentence">Sentence-based</SelectItem>
                    <SelectItem value="semantic">Semantic</SelectItem>
                    <SelectItem value="fixed">Fixed character</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-sm text-muted-foreground">
                  Token-based is recommended for most use cases
                </p>
              </div>

              <Separator />

              <div className="space-y-2">
                <Label htmlFor="chunk-size">Chunk Size (tokens)</Label>
                <Input
                  id="chunk-size"
                  type="number"
                  min={100}
                  max={8000}
                  defaultValue={config.chunking.chunk_size}
                  disabled={!config.is_mutable}
                />
                <p className="text-sm text-muted-foreground">
                  Recommended: 500-1500 tokens. Larger chunks preserve more context.
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="chunk-overlap">Chunk Overlap (tokens)</Label>
                <Input
                  id="chunk-overlap"
                  type="number"
                  min={0}
                  max={1000}
                  defaultValue={config.chunking.chunk_overlap}
                  disabled={!config.is_mutable}
                />
                <p className="text-sm text-muted-foreground">
                  Overlap helps maintain context between chunks. Usually 10-20% of chunk size.
                </p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="embedding">
          <Card>
            <CardHeader>
              <CardTitle>Embedding Settings</CardTitle>
              <CardDescription>Configure the embedding model for vector search</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-2">
                <Label htmlFor="embedding-provider">Provider</Label>
                <Select
                  defaultValue={config.embedding.provider}
                  disabled={!config.is_mutable}
                >
                  <SelectTrigger id="embedding-provider">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="openai">OpenAI</SelectItem>
                    <SelectItem value="huggingface">HuggingFace</SelectItem>
                    <SelectItem value="local">Local (Ollama)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="embedding-model">Model Name</Label>
                <Input
                  id="embedding-model"
                  defaultValue={config.embedding.model_name}
                  disabled={!config.is_mutable}
                  placeholder="text-embedding-3-small"
                />
                <p className="text-sm text-muted-foreground">
                  OpenAI: text-embedding-3-small, text-embedding-3-large, text-embedding-ada-002
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="embedding-batch">Batch Size</Label>
                <Input
                  id="embedding-batch"
                  type="number"
                  min={1}
                  max={1000}
                  defaultValue={config.embedding.batch_size}
                  disabled={!config.is_mutable}
                />
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="retrieval">
          <Card>
            <CardHeader>
              <CardTitle>Retrieval Settings</CardTitle>
              <CardDescription>Configure how documents are retrieved</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-2">
                <Label htmlFor="retrieval-mode">Retrieval Mode</Label>
                <Select
                  defaultValue={config.retrieval.mode}
                  disabled={!config.is_mutable}
                >
                  <SelectTrigger id="retrieval-mode">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="dense">Dense (Vector only)</SelectItem>
                    <SelectItem value="sparse">Sparse (BM25 only)</SelectItem>
                    <SelectItem value="hybrid">Hybrid (Dense + BM25)</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-sm text-muted-foreground">
                  Hybrid mode combines vector similarity with keyword matching for best results
                </p>
              </div>

              <Separator />

              <div className="space-y-2">
                <Label htmlFor="top-k">Top K Results</Label>
                <Input
                  id="top-k"
                  type="number"
                  min={1}
                  max={100}
                  defaultValue={config.retrieval.top_k}
                  disabled={!config.is_mutable}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="alpha">Alpha (Dense/Sparse Balance)</Label>
                <Input
                  id="alpha"
                  type="number"
                  min={0}
                  max={1}
                  step={0.1}
                  defaultValue={config.retrieval.alpha}
                  disabled={!config.is_mutable}
                />
                <p className="text-sm text-muted-foreground">
                  0 = pure sparse (BM25), 1 = pure dense (vector). 0.5 is balanced.
                </p>
              </div>

              <Separator />

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="enable-rerank">Enable Reranking</Label>
                  <p className="text-sm text-muted-foreground">
                    Use a reranker model to improve result quality
                  </p>
                </div>
                <Switch
                  id="enable-rerank"
                  defaultChecked={config.retrieval.enable_rerank}
                  disabled={!config.is_mutable}
                />
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="llm">
          <Card>
            <CardHeader>
              <CardTitle>LLM Settings</CardTitle>
              <CardDescription>Configure the language model for answer generation</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-2">
                <Label htmlFor="llm-provider">Provider</Label>
                <Select
                  defaultValue={config.llm.provider}
                  disabled={!config.is_mutable}
                >
                  <SelectTrigger id="llm-provider">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="openai">OpenAI</SelectItem>
                    <SelectItem value="anthropic">Anthropic</SelectItem>
                    <SelectItem value="local">Local (Ollama)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="llm-model">Model Name</Label>
                <Input
                  id="llm-model"
                  defaultValue={config.llm.model_name}
                  disabled={!config.is_mutable}
                  placeholder="gpt-4o-mini"
                />
                <p className="text-sm text-muted-foreground">
                  OpenAI: gpt-4o, gpt-4o-mini, gpt-4-turbo. Anthropic: claude-3-opus, claude-3-sonnet
                </p>
              </div>

              <Separator />

              <div className="space-y-2">
                <Label htmlFor="temperature">Temperature</Label>
                <Input
                  id="temperature"
                  type="number"
                  min={0}
                  max={2}
                  step={0.1}
                  defaultValue={config.llm.temperature}
                  disabled={!config.is_mutable}
                />
                <p className="text-sm text-muted-foreground">
                  Lower = more focused/deterministic. Higher = more creative/random.
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="max-tokens">Max Tokens</Label>
                <Input
                  id="max-tokens"
                  type="number"
                  min={1}
                  max={128000}
                  defaultValue={config.llm.max_tokens}
                  disabled={!config.is_mutable}
                />
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
