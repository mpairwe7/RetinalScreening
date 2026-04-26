"use client";

import { Filter, Library } from "lucide-react";
import { useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useDiseases } from "@/lib/hooks/use-diseases";
import type { ReferralPriority } from "@/lib/api/types";
import { cn } from "@/lib/utils/cn";

const PRIORITY_VARIANT: Record<
  ReferralPriority,
  "destructive" | "warning" | "info" | "secondary"
> = {
  urgent: "destructive",
  soon: "warning",
  routine: "info",
  follow_up: "secondary",
};

const CATEGORY_LABEL: Record<string, string> = {
  vascular: "Vascular",
  structural: "Structural",
  inflammatory: "Inflammatory",
  infectious: "Infectious",
  glaucoma: "Glaucoma",
  myopia: "Myopia",
  neoplastic: "Neoplastic",
  other: "Other",
};

export default function DiseasesPage() {
  const { data, isLoading, isError } = useDiseases();
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<string>("all");

  const filtered = useMemo(() => {
    if (!data) return [];
    const q = query.trim().toLowerCase();
    return data.diseases.filter((d) => {
      const matchesCategory = category === "all" || d.category === category;
      const matchesQuery =
        !q ||
        d.code.toLowerCase().includes(q) ||
        d.name.toLowerCase().includes(q);
      return matchesCategory && matchesQuery;
    });
  }, [data, query, category]);

  const categories = useMemo(() => {
    if (!data) return [];
    return Array.from(new Set(data.diseases.map((d) => d.category)));
  }, [data]);

  return (
    <div className="container py-10 lg:py-14 space-y-8">
      <header className="space-y-2 max-w-2xl">
        <Badge variant="info">
          <Library className="size-3" />
          Disease catalog
        </Badge>
        <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">
          The 45 conditions we screen for
        </h1>
        <p className="text-muted-foreground">
          Each output dimension of the SceneGraphTransformer model corresponds
          to one of the conditions below, grouped by anatomical category and
          referral priority.
        </p>
      </header>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <input
            type="search"
            placeholder="Search by code or name…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="w-full h-10 rounded-md border bg-background px-3 text-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          />
        </div>
        <div className="flex items-center gap-2 overflow-x-auto scrollbar-thin">
          <Filter className="size-4 text-muted-foreground shrink-0" />
          <CategoryChip
            active={category === "all"}
            onClick={() => setCategory("all")}
            label="All"
          />
          {categories.map((c) => (
            <CategoryChip
              key={c}
              active={category === c}
              onClick={() => setCategory(c)}
              label={CATEGORY_LABEL[c] ?? c}
            />
          ))}
        </div>
      </div>

      {isError && (
        <Card>
          <CardContent className="p-6 text-sm text-destructive">
            Could not load disease catalog. Make sure the backend is running.
          </CardContent>
        </Card>
      )}

      {isLoading && (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {Array.from({ length: 9 }).map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
      )}

      {data && (
        <>
          <p className="text-xs text-muted-foreground">
            Showing {filtered.length} of {data.total} diseases
          </p>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {filtered.map((d) => (
              <Card key={d.code} className="transition-colors hover:border-primary/40">
                <CardContent className="p-4">
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <Badge variant="outline" className="font-mono text-[10px]">
                      {d.code}
                    </Badge>
                    <Badge variant={PRIORITY_VARIANT[d.referral_priority]}>
                      {d.referral_priority.replace("_", " ")}
                    </Badge>
                  </div>
                  <p className="font-medium leading-snug">{d.name}</p>
                  <p className="text-xs text-muted-foreground mt-1.5 capitalize">
                    {CATEGORY_LABEL[d.category] ?? d.category}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function CategoryChip({
  active,
  onClick,
  label,
}: {
  active: boolean;
  onClick: () => void;
  label: string;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "shrink-0 rounded-full px-3 py-1 text-xs font-medium border transition-colors",
        active
          ? "bg-primary text-primary-foreground border-primary"
          : "bg-background hover:bg-accent",
      )}
    >
      {label}
    </button>
  );
}
