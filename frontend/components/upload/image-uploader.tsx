"use client";

import {
  CloudUpload,
  ImagePlus,
  Loader2,
  ScanEye,
  ShieldAlert,
  Sparkles,
  Trash2,
  Wand2,
} from "lucide-react";
import { useCallback, useMemo, useState } from "react";
import { useDropzone, type FileRejection } from "react-dropzone";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { ApiError } from "@/lib/api/types";
import { usePredict } from "@/lib/hooks/use-predict";
import { useSettingsStore } from "@/lib/stores/settings-store";
import { cn } from "@/lib/utils/cn";
import { formatBytes } from "@/lib/utils/format";

const MAX_BYTES = 10 * 1024 * 1024;
const ACCEPT = {
  "image/jpeg": [".jpg", ".jpeg"],
  "image/png": [".png"],
  "image/webp": [".webp"],
};

export function ImageUploader() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);

  const threshold = useSettingsStore((s) => s.threshold);
  const topK = useSettingsStore((s) => s.topK);
  const predict = usePredict();

  const onDrop = useCallback(
    (accepted: File[], rejections: FileRejection[]) => {
      if (rejections.length > 0) {
        const reason = rejections[0]?.errors[0]?.message ?? "Invalid file";
        toast.error("File rejected", { description: reason });
        return;
      }
      const next = accepted[0];
      if (!next) return;
      setFile(next);
      setPreview((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return URL.createObjectURL(next);
      });
    },
    [],
  );

  const { getRootProps, getInputProps, isDragActive, open } = useDropzone({
    onDrop,
    accept: ACCEPT,
    maxFiles: 1,
    maxSize: MAX_BYTES,
    multiple: false,
    noClick: true,
    noKeyboard: true,
  });

  const reset = () => {
    if (preview) URL.revokeObjectURL(preview);
    setFile(null);
    setPreview(null);
  };

  const submit = (strict = true) => {
    if (!file) return;
    predict.mutate({ file, threshold, topK, strict });
  };

  const wasRejectedAsNonFundus =
    predict.error instanceof ApiError &&
    predict.error.code === "not_a_fundus_image";
  const rejectionQuality = wasRejectedAsNonFundus
    ? predict.error?.quality
    : undefined;

  const subtitle = useMemo(
    () => "JPEG, PNG, or WebP — up to 10 MB. 224×224 minimum recommended.",
    [],
  );

  return (
    <Card className="overflow-hidden">
      <CardContent className="p-0">
        <div
          {...getRootProps()}
          className={cn(
            "relative grid place-items-center transition-all border-2 border-dashed",
            "min-h-[280px] sm:min-h-[360px]",
            isDragActive
              ? "border-primary bg-primary/5"
              : "border-border/60 hover:border-primary/40 hover:bg-accent/30",
            preview && "border-solid border-border/60",
          )}
        >
          <input {...getInputProps()} aria-label="Upload retinal image" />

          {!preview ? (
            <div className="text-center px-6 py-10 max-w-md animate-fade-in-up">
              <div className="mx-auto mb-4 grid size-14 place-items-center rounded-2xl bg-primary/10 text-primary ring-1 ring-primary/20">
                <CloudUpload className="size-7" />
              </div>
              <h3 className="text-lg font-semibold mb-1.5 text-balance">
                Upload a retinal fundus image
              </h3>
              <p className="text-sm text-muted-foreground mb-5 text-balance">
                {subtitle}
              </p>
              <div className="flex flex-wrap items-center justify-center gap-2">
                <Button onClick={open} size="lg">
                  <ImagePlus className="size-4" />
                  Choose image
                </Button>
                <span className="text-xs text-muted-foreground">
                  or drag and drop
                </span>
              </div>
            </div>
          ) : (
            <div className="grid sm:grid-cols-[minmax(0,1fr)_280px] w-full">
              <div className="relative aspect-square sm:aspect-auto sm:min-h-[360px] bg-black/5 dark:bg-black/40">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={preview}
                  alt={file?.name ?? "Selected retinal image"}
                  className="absolute inset-0 size-full object-contain"
                />
              </div>

              <div className="flex flex-col p-5 gap-4 bg-background">
                <div>
                  <p className="text-xs uppercase tracking-wider text-muted-foreground mb-1">
                    Selected file
                  </p>
                  <p className="font-medium truncate" title={file?.name}>
                    {file?.name}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {file ? formatBytes(file.size) : ""}
                  </p>
                </div>

                <Separator />

                <dl className="grid grid-cols-2 gap-3 text-xs">
                  <div>
                    <dt className="text-muted-foreground">Threshold</dt>
                    <dd className="font-medium tabular-nums">
                      {(threshold * 100).toFixed(0)}%
                    </dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Top K</dt>
                    <dd className="font-medium tabular-nums">{topK}</dd>
                  </div>
                </dl>

                <div className="mt-auto space-y-2 pt-2">
                  {wasRejectedAsNonFundus && (
                    <div className="rounded-md border border-destructive/40 bg-destructive/5 p-3 text-xs space-y-2 animate-fade-in">
                      <div className="flex items-start gap-2">
                        <ShieldAlert className="size-3.5 mt-0.5 shrink-0 text-destructive" />
                        <div className="leading-snug space-y-1.5">
                          <p>
                            <strong>Image rejected.</strong> This does not look
                            like a retinal fundus photograph.
                          </p>
                          {rejectionQuality && (
                            <>
                              <p className="text-[11px] text-muted-foreground">
                                Fundus likelihood:{" "}
                                <span className="font-mono tabular-nums">
                                  {(rejectionQuality.score * 100).toFixed(0)}%
                                </span>
                              </p>
                              {rejectionQuality.warnings.length > 0 && (
                                <ul className="list-disc list-inside text-[11px] text-muted-foreground space-y-0.5">
                                  {rejectionQuality.warnings
                                    .slice(0, 2)
                                    .map((w) => (
                                      <li key={w}>{w}</li>
                                    ))}
                                </ul>
                              )}
                            </>
                          )}
                        </div>
                      </div>
                      <Button
                        onClick={() => submit(false)}
                        variant="outline"
                        size="sm"
                        className="w-full border-destructive/40 text-destructive hover:bg-destructive/10"
                        disabled={predict.isPending}
                      >
                        Run anyway (predictions will be flagged)
                      </Button>
                    </div>
                  )}
                  <Button
                    onClick={() => submit(true)}
                    disabled={predict.isPending}
                    className="w-full"
                    size="lg"
                  >
                    {predict.isPending ? (
                      <>
                        <Loader2 className="size-4 animate-spin" />
                        Analyzing…
                      </>
                    ) : (
                      <>
                        <ScanEye className="size-4" />
                        Run analysis
                      </>
                    )}
                  </Button>
                  <div className="grid grid-cols-2 gap-2">
                    <Button onClick={open} variant="outline" size="sm">
                      <Wand2 className="size-3.5" />
                      Replace
                    </Button>
                    <Button
                      onClick={reset}
                      variant="ghost"
                      size="sm"
                      disabled={predict.isPending}
                    >
                      <Trash2 className="size-3.5" />
                      Remove
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {predict.isPending && (
            <div className="absolute inset-0 grid place-items-center bg-background/70 backdrop-blur-sm">
              <div className="flex items-center gap-2 rounded-full border bg-background px-4 py-2 shadow">
                <Sparkles className="size-4 text-primary animate-pulse" />
                <span className="text-sm font-medium">
                  Running multi-label inference…
                </span>
              </div>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
