import type { Metadata } from "next";
import { ResetForm } from "@/components/ResetForm";

export const metadata: Metadata = {
  title: "Choose a new password",
  robots: { index: false },
  referrer: "no-referrer",
};

export default function ResetPasswordPage() {
  return (
    <div className="app-shell">
      <main className="wrap" style={{ maxWidth: "26rem", paddingBlock: "4rem" }}>
        <ResetForm />
      </main>
    </div>
  );
}
