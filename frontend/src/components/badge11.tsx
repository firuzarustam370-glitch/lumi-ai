export type BadgeAvatar = {
  id: string;
  name: string;
  image?: string;
};

function initials(name: string) {
  return name
    .split(" ")
    .map((part) => part[0])
    .filter(Boolean)
    .join("")
    .slice(0, 2);
}

export default function BadgeWithAvatar({
  users,
  onRemove,
}: {
  users: BadgeAvatar[];
  onRemove?: (id: string) => void;
}) {
  return (
    <div className="badge-row">
      {users.map((user) => (
        <span className="avatar-badge" key={user.id}>
          <span className="avatar-badge-face">
            {user.image ? <img src={user.image} alt="" /> : initials(user.name)}
          </span>
          <span>{user.name}</span>
          {onRemove && (
            <button type="button" aria-label={`Убрать ${user.name}`} onClick={() => onRemove(user.id)}>
              <svg viewBox="0 0 12 12" aria-hidden="true">
                <path d="M3 3l6 6M9 3L3 9" />
              </svg>
            </button>
          )}
        </span>
      ))}
    </div>
  );
}
