"use client";

import { AlertOctagon, RotateCcw } from "lucide-react";
import { useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="container py-16">
      <Card className="border-destructive/30 bg-destructive/5 max-w-xl">
        <CardContent className="p-6 space-y-3">
          <div className="flex items-center gap-2 text-destructive">
            <AlertOctagon className="size-5" />
            <h2 className="font-semibold">Something went wrong</h2>
          </div>
          <p className="text-sm text-muted-foreground">
            {error.message || "An unexpected error occurred while rendering this page."}
          </p>
          {error.digest && (
            <p className="text-xs font-mono text-muted-foreground/70">
              digest: {error.digest}
            </p>
          )}
          <Button onClick={reset} variant="outline" size="sm">
            <RotateCcw className="size-3.5" />
            Try again
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
