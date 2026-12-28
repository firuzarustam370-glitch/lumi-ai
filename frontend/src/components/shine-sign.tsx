export function ShineSign({
  title,
  detail,
  badge,
  active = false,
  onClick,
}: {
  title: string;
  detail: string;
  badge: string;
  active?: boolean;
  onClick?: () => void;
}) {
  const Tag = onClick ? "button" : "div";
  return (
    <Tag className={`shine-sign ${active ? "on" : ""}`} onClick={onClick} type={onClick ? "button" : undefined}>
      <span className="shine-sign-body">
        <span className="shine-sign-mark" aria-hidden="true">✦</span>
        <span>
          <strong>{title}</strong>
          <small>{detail}</small>
        </span>
        <span className="pass-secure">
          <i />
          {badge}
        </span>
      </span>
    </Tag>
  );
}
