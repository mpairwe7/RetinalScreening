import { ShieldAlert } from "lucide-react";

export function Footer() {
  return (
    <footer className="mt-24 border-t border-border/60">
      <div className="container py-8 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="space-y-1">
          <p className="text-sm font-medium">Retinal Screening Platform v2.0</p>
          <p className="text-xs text-muted-foreground">
            Multi-label AI screening for 45 retinal conditions.
          </p>
        </div>
        <div className="flex items-start gap-2 text-xs text-muted-foreground max-w-md">
          <ShieldAlert className="size-4 mt-0.5 shrink-0 text-warning" />
          <p>
            <strong className="text-foreground">For research and screening assistance only.</strong>{" "}
            Not a substitute for clinical diagnosis. All results require
            confirmation by a qualified ophthalmologist.
          </p>
        </div>
      </div>
    </footer>
  );
}
