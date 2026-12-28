import { useRef, useState } from "react";

export type DockIcon = "academy" | "languages" | "faculty" | "cabinet";

export type DockItem = {
  label: string;
  icon: DockIcon;
  active?: boolean;
  onClick: () => void;
};

function DockGlyph({ icon }: { icon: DockIcon }) {
  if (icon === "languages") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M4.5 6h6c1 0 2 .5 2.5 1.3C13.5 6.5 14.5 6 15.5 6h4v12h-4c-1 0-2 .4-2.5 1-.5-.6-1.5-1-2.5-1h-6V6z" fill="none" stroke="currentColor" strokeWidth="1.7" />
      </svg>
    );
  }
  if (icon === "faculty") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3l7 3v6c0 4.2-2.8 7.2-7 9-4.2-1.8-7-4.8-7-9V6l7-3z" fill="none" stroke="currentColor" strokeWidth="1.7" />
        <path d="M12 8v6M9 11h6" fill="none" stroke="currentColor" strokeWidth="1.7" />
      </svg>
    );
  }
  if (icon === "cabinet") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="8" r="3" fill="none" stroke="currentColor" strokeWidth="1.7" />
        <path d="M6 19c1.2-3 3.2-4.5 6-4.5S16.8 16 18 19" fill="none" stroke="currentColor" strokeWidth="1.7" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 11l8-6 8 6" fill="none" stroke="currentColor" strokeWidth="1.7" />
      <path d="M7 10.5V19h10v-8.5" fill="none" stroke="currentColor" strokeWidth="1.7" />
    </svg>
  );
}

function DockButton({ item, mouseX }: { item: DockItem; mouseX: number | null }) {
  const ref = useRef<HTMLButtonElement>(null);
  let scale = 1;
  if (mouseX != null && ref.current) {
    const rect = ref.current.getBoundingClientRect();
    const distance = Math.abs(mouseX - (rect.left + rect.width / 2));
    const near = Math.max(0, 1 - distance / 150);
    scale = 1 + near * 0.8;
  }
  return (
    <button
      ref={ref}
      type="button"
      className={`dock-item ${item.active ? "on" : ""}`}
      style={{ transform: `scale(${scale.toFixed(3)})` }}
      aria-label={item.label}
      aria-current={item.active ? "page" : undefined}
      onClick={item.onClick}
    >
      <span className="dock-tip">{item.label}</span>
      <DockGlyph icon={item.icon} />
    </button>
  );
}

export function Dock({ items }: { items: DockItem[] }) {
  const [mouseX, setMouseX] = useState<number | null>(null);
  return (
    <nav
      className="dock"
      aria-label="Разделы академии"
      onMouseMove={(event) => setMouseX(event.clientX)}
      onMouseLeave={() => setMouseX(null)}
    >
      {items.map((item) => (
        <DockButton key={item.label} item={item} mouseX={mouseX} />
      ))}
    </nav>
  );
}
