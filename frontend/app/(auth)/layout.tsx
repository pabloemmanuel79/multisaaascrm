/**
 * Layout de autenticación — centrado, sin sidebar.
 */
export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen" style={{ background: "#0F172A" }}>
      {children}
    </div>
  );
}
