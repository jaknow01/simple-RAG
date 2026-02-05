import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import type { EvaluationMetrics } from "@/lib/api/types"

interface AnswerQualityMetricsProps {
  metrics: EvaluationMetrics
}

export function AnswerQualityMetrics({ metrics }: AnswerQualityMetricsProps) {
  // Only show if answer similarity metrics are available
  if (
    metrics.avg_answer_similarity === undefined ||
    metrics.avg_answer_similarity === null ||
    metrics.questions_with_answers === 0
  ) {
    return null
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Answer Quality</CardTitle>
        <CardDescription>
          Cosine similarity between generated and expected answers
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          <MetricRow
            label="Average Similarity"
            value={(metrics.avg_answer_similarity * 100).toFixed(1) + "%"}
            description="Mean similarity across all questions with expected answers"
          />
          {metrics.min_answer_similarity !== undefined && metrics.min_answer_similarity !== null && (
            <MetricRow
              label="Min Similarity"
              value={(metrics.min_answer_similarity * 100).toFixed(1) + "%"}
              description="Lowest similarity score (worst answer)"
            />
          )}
          {metrics.max_answer_similarity !== undefined && metrics.max_answer_similarity !== null && (
            <MetricRow
              label="Max Similarity"
              value={(metrics.max_answer_similarity * 100).toFixed(1) + "%"}
              description="Highest similarity score (best answer)"
            />
          )}
          <MetricRow
            label="Questions with Answers"
            value={metrics.questions_with_answers.toString()}
            description="Number of questions with expected answers evaluated"
          />
        </div>
      </CardContent>
    </Card>
  )
}

interface MetricRowProps {
  label: string
  value: string
  description?: string
}

function MetricRow({ label, value, description }: MetricRowProps) {
  return (
    <div className="flex items-start justify-between border-b pb-2 last:border-0 last:pb-0">
      <div className="space-y-0.5">
        <p className="text-sm font-medium">{label}</p>
        {description && (
          <p className="text-xs text-muted-foreground">{description}</p>
        )}
      </div>
      <p className="text-lg font-semibold">{value}</p>
    </div>
  )
}
