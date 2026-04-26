import { ScanEye } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

export function EmptyState() {
  return (
    <Card className="border-dashed">
      <CardContent className="grid place-items-center text-center py-16 px-6">
        <div className="grid size-12 place-items-center rounded-xl bg-muted text-muted-foreground mb-4">
          <ScanEye className="size-6" />
        </div>
        <h3 className="font-medium">No analysis yet</h3>
        <p className="text-sm text-muted-foreground max-w-sm mt-1">
          Upload a retinal fundus image on the left to see ranked predictions,
          uncertainty metrics and clinical recommendations here.
        </p>
      </CardContent>
    </Card>
  );
}
