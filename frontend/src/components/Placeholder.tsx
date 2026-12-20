// Shown on pages that their owner has not built yet. Delete the import when you build the page.
export function Placeholder({ title, owner, feature, children }: {
  title: string; owner: string; feature: string; children?: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-dashed p-8">
      <h1 className="text-xl font-semibold">{title}</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Not built yet · owner: {owner} · {feature} · see docs/CONTRACT.md
      </p>
      {children}
    </div>
  );
}
