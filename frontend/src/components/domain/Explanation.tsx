import { Bot, FileText } from "lucide-react";
import { Badge } from "@/components/ui/Badge";

/** The text explanation + where it came from. The decision itself is always made by the deterministic policy engine. */
export function Explanation({ reason, action, source }: { reason: string; action: string; source: string }) {
  const isLLM = source !== "fallback_template";
  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <Badge tone={isLLM ? "accent" : "neutral"}>{isLLM ? <Bot className="h-3.5 w-3.5" /> : <FileText className="h-3.5 w-3.5" />}{isLLM ? "AI-phrased" : "Template-phrased"}</Badge>
        <span className="text-xs text-faint">The decision is set by the policy engine; text only explains it.</span>
      </div>
      <p className="text-sm leading-relaxed text-ink">{reason}</p>
      <div className="rounded-lg border border-brand-100 bg-brand-50/60 p-3 text-sm text-navy-900"><span className="font-medium">Suggested action: </span>{action}</div>
    </div>
  );
}
