import React from "react"
import { useParams, Link, useNavigate } from "react-router-dom"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { useForm, Controller } from "react-hook-form"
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
import { IdDisplay } from "@/components/id-display"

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

  const form = useForm<RAGConfigUpdateRequest>({
    defaultValues: config ? {
      name: config.name,
      description: config.description || "",
      chunking: config.chunking,
      embedding: config.embedding,
      retrieval: config.retrieval,
      llm: config.llm,
    } : undefined,
  })

  // Reset form when config changes
  React.useEffect(() => {
    if (config) {
      form.reset({
        name: config.name,
        description: config.description || "",
        chunking: config.chunking,
        embedding: config.embedding,
        retrieval: config.retrieval,
        llm: config.llm,
      })
    }
  }, [config, form])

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

  const handleSave = form.handleSubmit((data) => {
    updateMutation.mutate(data)
  })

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
            <div className="mt-1">
              <IdDisplay id={config.id} truncateLength={12} />
            </div>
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
                  {...form.register("name")}
                  disabled={!config.is_mutable}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="description">Description</Label>
                <Textarea
                  id="description"
                  {...form.register("description")}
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
                <Controller
                  name="chunking.strategy"
                  control={form.control}
                  render={({ field }) => (
                    <Select
                      value={field.value}
                      onValueChange={field.onChange}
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
                  )}
                />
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
                  {...form.register("chunking.chunk_size", { valueAsNumber: true })}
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
                  {...form.register("chunking.chunk_overlap", { valueAsNumber: true })}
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
                <Controller
                  name="embedding.provider"
                  control={form.control}
                  render={({ field }) => (
                    <Select
                      value={field.value}
                      onValueChange={field.onChange}
                      disabled={!config.is_mutable}
                    >
                      <SelectTrigger id="embedding-provider">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="openai">OpenAI</SelectItem>
                        <SelectItem value="google">Google</SelectItem>
                        <SelectItem value="huggingface">HuggingFace</SelectItem>
                        <SelectItem value="local">Local (Ollama)</SelectItem>
                      </SelectContent>
                    </Select>
                  )}
                />
              </div>

              {form.watch("embedding.provider") === "local" && (
                <div className="space-y-2">
                  <Label htmlFor="embedding-ollama-url">Ollama Server URL</Label>
                  <Input
                    id="embedding-ollama-url"
                    {...form.register("embedding.ollama_url")}
                    disabled={!config.is_mutable}
                    placeholder="http://localhost:11434"
                  />
                  <p className="text-sm text-muted-foreground">
                    Enter the URL where your Ollama server is running (required for local embeddings)
                  </p>
                </div>
              )}

              <div className="space-y-2">
                <Label htmlFor="embedding-model">Model Name</Label>
                <Input
                  id="embedding-model"
                  {...form.register("embedding.model_name")}
                  disabled={!config.is_mutable}
                  placeholder="text-embedding-3-small"
                />
                <p className="text-sm text-muted-foreground">
                  OpenAI: text-embedding-3-small, text-embedding-3-large. Local: nomic-embed-text, mxbai-embed-large
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="embedding-batch">Batch Size</Label>
                <Input
                  id="embedding-batch"
                  type="number"
                  min={1}
                  max={1000}
                  {...form.register("embedding.batch_size", { valueAsNumber: true })}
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
                <Controller
                  name="retrieval.mode"
                  control={form.control}
                  render={({ field }) => (
                    <Select
                      value={field.value}
                      onValueChange={field.onChange}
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
                  )}
                />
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
                  {...form.register("retrieval.top_k", { valueAsNumber: true })}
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
                  {...form.register("retrieval.alpha", { valueAsNumber: true })}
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
                  {...form.register("retrieval.enable_rerank")}
                  checked={form.watch("retrieval.enable_rerank")}
                  onCheckedChange={(checked) => form.setValue("retrieval.enable_rerank", checked)}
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
                <Controller
                  name="llm.provider"
                  control={form.control}
                  render={({ field }) => (
                    <Select
                      value={field.value}
                      onValueChange={field.onChange}
                      disabled={!config.is_mutable}
                    >
                      <SelectTrigger id="llm-provider">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="openai">OpenAI</SelectItem>
                        <SelectItem value="google">Google</SelectItem>
                        <SelectItem value="anthropic">Anthropic</SelectItem>
                        <SelectItem value="local">Local (Ollama)</SelectItem>
                      </SelectContent>
                    </Select>
                  )}
                />
              </div>

              {form.watch("llm.provider") === "local" && (
                <div className="space-y-2">
                  <Label htmlFor="ollama-url">Ollama Server URL</Label>
                  <Input
                    id="ollama-url"
                    {...form.register("llm.ollama_url")}
                    disabled={!config.is_mutable}
                    placeholder="http://localhost:11434"
                  />
                  <p className="text-sm text-muted-foreground">
                    Enter the URL where your Ollama server is running (required for local LLM)
                  </p>
                </div>
              )}

              <div className="space-y-2">
                <Label htmlFor="llm-model">Model Name</Label>
                <Input
                  id="llm-model"
                  {...form.register("llm.model_name")}
                  disabled={!config.is_mutable}
                  placeholder="gpt-4o-mini"
                />
                <p className="text-sm text-muted-foreground">
                  OpenAI: gpt-4o, gpt-4o-mini, gpt-4-turbo. Anthropic: claude-3-opus, claude-3-sonnet. Local: llama3:8b, mistral:7b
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
                  {...form.register("llm.temperature", { valueAsNumber: true })}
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
                  {...form.register("llm.max_tokens", { valueAsNumber: true })}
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
