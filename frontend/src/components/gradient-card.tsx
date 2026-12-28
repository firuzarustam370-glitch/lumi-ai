type GradientCardProps = {
  code: string;
  badge: string;
  dot: string;
  title: string;
  nativeName: string;
  description: string;
  cta: string;
  direction?: string;
  disabled?: boolean;
  onSelect: () => void;
};

export function GradientCard({
  code,
  badge,
  dot,
  title,
  nativeName,
  description,
  cta,
  direction,
  disabled,
  onSelect,
}: GradientCardProps) {
  return (
    <button className={`gradient-card gradient-${code}`} disabled={disabled} onClick={onSelect}>
      <span className="gradient-mark" dir={direction} aria-hidden="true">{nativeName}</span>
      <span className="gradient-badge">
        <i style={{ background: dot }} />
        {badge}
      </span>
      <strong>{title}</strong>
      <p>{description}</p>
      <span className="gradient-cta">{cta}</span>
    </button>
  );
}
