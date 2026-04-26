import {
  Activity,
  Brain,
  Cpu,
  GitBranch,
  ScanEye,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export default function AboutPage() {
  return (
    <div className="container py-10 lg:py-14 max-w-4xl space-y-10">
      <header className="space-y-2">
        <Badge variant="info">
          <Sparkles className="size-3" />
          About the platform
        </Badge>
        <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">
          Built for guarded screening workflows
        </h1>
        <p className="text-muted-foreground">
          Retinal Screening pairs a multi-resolution vision transformer with a
          modern web stack to deliver fast ranked outputs across 45 conditions
          with explicit image-quality and deployment safeguards.
        </p>
      </header>

      <section className="grid sm:grid-cols-2 gap-4">
        <FeatureCard
          icon={<Brain className="size-5" />}
          title="SceneGraphTransformer"
          body="Multi-resolution Vision Transformer (224/160/128) with 12-region spatial decomposition, sparse top-k attention, and a 3-branch ensemble for uncertainty estimation."
        />
        <FeatureCard
          icon={<ScanEye className="size-5" />}
          title="45-class output"
          body="Sigmoid head produces independent probabilities for each retinal condition — supports multi-disease detection rather than forcing a single label."
        />
        <FeatureCard
          icon={<Cpu className="size-5" />}
          title="Guarded inference"
          body="CPU or CUDA inference with readiness checks, rate limits, API-key protection, and a fundus safety gate that blocks non-eye images by default."
        />
        <FeatureCard
          icon={<Activity className="size-5" />}
          title="Heuristic uncertainty"
          body="Per-prediction confidence bands, top-1 vs top-2 gap, entropy, and a heuristic reliability score help operators triage outputs without claiming formal calibration."
        />
      </section>

      <section className="space-y-4">
        <h2 className="text-xl font-semibold tracking-tight">Stack</h2>
        <Card>
          <CardContent className="p-6 grid sm:grid-cols-2 gap-6">
            <Stack
              title="Backend"
              items={[
                "Python 3.12 + uv",
                "FastAPI 0.115 (Pydantic v2)",
                "PyTorch 2.5 + timm",
                "structlog (JSON / dev console)",
                "Auth, rate limiting, readiness probes",
                "pytest + httpx for ASGI tests",
              ]}
            />
            <Stack
              title="Frontend"
              items={[
                "Next.js 16 (App Router, Turbopack)",
                "Bun 1.x runtime + package manager",
                "React 19 + TypeScript strict",
                "Server-side API proxy + TanStack Query v5",
                "Tailwind CSS + shadcn/ui",
                "Recharts, Sonner, Lucide",
              ]}
            />
          </CardContent>
        </Card>
      </section>

      <section className="space-y-4">
        <h2 className="text-xl font-semibold tracking-tight">How a request flows</h2>
        <Card>
          <CardContent className="p-6 space-y-3 text-sm">
            <Step
              n={1}
              title="Upload"
              desc="Browser sends the image to the Next.js API proxy, which forwards it server-side to FastAPI with deployment credentials attached."
            />
            <Step
              n={2}
              title="Validate & decode"
              desc="FastAPI enforces auth, rate limits, content-size and pixel-count bounds, then decodes the bytes into an RGB image."
            />
            <Step
              n={3}
              title="Safety gate"
              desc="A heuristic fundus gate rejects non-eye uploads or marks borderline images as lower-confidence screening inputs."
            />
            <Step
              n={4}
              title="Preprocess"
              desc="Accepted images are resized to 224×224, ImageNet-normalized, and transposed to NCHW float32."
            />
            <Step
              n={5}
              title="Inference"
              desc="SceneGraphTransformer runs in torch.inference_mode and applies sigmoid to get 45 per-class probabilities."
            />
            <Step
              n={6}
              title="Post-process"
              desc="Service ranks predictions, computes heuristic uncertainty metrics, and suppresses clinical recommendations for demo-mode or non-fundus results."
            />
            <Step
              n={7}
              title="Render"
              desc="TanStack Query commits the result to a Zustand store; React components surface the quality gate, review status, charts, and any warnings."
            />
          </CardContent>
        </Card>
      </section>

      <Card className="border-warning/40 bg-warning/5">
        <CardContent className="p-6 flex items-start gap-3">
          <ShieldAlert className="size-5 text-warning shrink-0 mt-0.5" />
          <div className="text-sm">
            <p className="font-semibold mb-1">Not a medical device.</p>
            <p className="text-muted-foreground leading-relaxed">
              This platform is for research and clinical screening assistance only.
              All predictions must be confirmed by a qualified ophthalmologist
              before any diagnosis or treatment decision.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

function FeatureCard({
  icon,
  title,
  body,
}: {
  icon: React.ReactNode;
  title: string;
  body: string;
}) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <span className="grid size-9 place-items-center rounded-md bg-primary/10 text-primary ring-1 ring-primary/20">
            {icon}
          </span>
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <CardDescription className="leading-relaxed">{body}</CardDescription>
      </CardContent>
    </Card>
  );
}

function Stack({ title, items }: { title: string; items: string[] }) {
  return (
    <div>
      <h3 className="font-semibold mb-3 flex items-center gap-2">
        <GitBranch className="size-4 text-muted-foreground" />
        {title}
      </h3>
      <ul className="space-y-1.5 text-sm text-muted-foreground">
        {items.map((i) => (
          <li key={i} className="flex items-start gap-2">
            <span className="mt-1.5 size-1.5 rounded-full bg-primary shrink-0" />
            {i}
          </li>
        ))}
      </ul>
    </div>
  );
}

function Step({ n, title, desc }: { n: number; title: string; desc: string }) {
  return (
    <div className="flex gap-3">
      <span className="grid size-7 place-items-center rounded-full bg-primary/10 text-primary text-xs font-semibold shrink-0">
        {n}
      </span>
      <div>
        <p className="font-medium">{title}</p>
        <p className="text-muted-foreground">{desc}</p>
      </div>
    </div>
  );
}
