"use client";

import { Eye, Github } from "lucide-react";
import Link from "next/link";
import { ApiStatus } from "@/components/shared/api-status";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { Button } from "@/components/ui/button";

export function Header() {
  return (
    <header className="sticky top-0 z-40 w-full border-b border-border/60 glass">
      <div className="container flex h-16 items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2.5 group">
          <span className="grid size-9 place-items-center rounded-lg bg-primary/10 text-primary ring-1 ring-primary/20 group-hover:bg-primary/15 transition-colors">
            <Eye className="size-5" />
          </span>
          <div className="leading-tight">
            <p className="font-semibold tracking-tight">Retinal Screening</p>
            <p className="text-[11px] text-muted-foreground -mt-0.5">
              AI-Assisted Fundus Analysis
            </p>
          </div>
        </Link>

        <nav className="hidden md:flex items-center gap-1 text-sm">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/">Analyze</Link>
          </Button>
          <Button variant="ghost" size="sm" asChild>
            <Link href="/diseases">Disease Catalog</Link>
          </Button>
          <Button variant="ghost" size="sm" asChild>
            <Link href="/about">About</Link>
          </Button>
        </nav>

        <div className="flex items-center gap-2">
          <ApiStatus />
          <ThemeToggle />
          <Button
            variant="ghost"
            size="icon"
            aria-label="GitHub"
            asChild
            className="hidden sm:inline-flex"
          >
            <a href="https://github.com" target="_blank" rel="noreferrer">
              <Github className="size-4" />
            </a>
          </Button>
        </div>
      </div>
    </header>
  );
}
