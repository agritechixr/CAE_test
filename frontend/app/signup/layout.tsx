import AuthHelp from "@/components/AuthHelp";

/** The page, then where to write for help. */
export default function Layout({ children }: { children: React.ReactNode }) {
  return <>{children}<div className="auth-help-wrap"><AuthHelp /></div></>;
}
