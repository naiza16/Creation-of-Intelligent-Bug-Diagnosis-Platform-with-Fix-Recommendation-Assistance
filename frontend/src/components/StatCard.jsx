export default function StatCard({ title, value, description }) {
  return <section className="card stat" aria-label={title}>
    <span>{title}</span><strong>{value ?? "—"}</strong>
    {description && <small>{description}</small>}
  </section>
}
