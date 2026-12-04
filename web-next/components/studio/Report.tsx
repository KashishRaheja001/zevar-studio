"use client";
import { createContext, useCallback, useContext, useMemo, useState, type FormEvent, type ReactNode } from "react";
import { api } from "@/lib/api";
import { CloseButton, Modal } from "@/components/Modal";
import { BusyButton, ErrorText } from "@/components/ui";
import { useToast } from "@/components/Toasts";

const Ctx = createContext<(jobId: string) => void>(() => {});
export const useReport = () => useContext(Ctx);

/** "Report a problem" dialog, shared by the results and My photos. */
export function ReportProvider({ children }: { children: ReactNode }) {
  const [jobId, setJobId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  const open = useCallback((id: string) => { setError(""); setJobId(id); }, []);
  const value = useMemo(() => open, [open]);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!jobId) return;
    const message = String(new FormData(e.currentTarget).get("message") || "").trim();
    if (message.length < 5) { setError("Tell us a little more (at least 5 characters)."); return; }
    setBusy(true);
    setError("");
    try {
      await api.report(jobId, message);
      setJobId(null);
      toast("Thanks. We will review this photo and get back to you.");
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Could not send the report.");
    } finally { setBusy(false); }
  }

  return (
    <Ctx.Provider value={value}>
      {children}
      <Modal open={jobId !== null} onClose={() => setJobId(null)} labelledBy="report-title">
        <form className="dialog-body" onSubmit={submit} noValidate>
          <div className="dialog-head"><h2 id="report-title">Report a problem</h2><CloseButton onClick={() => setJobId(null)} /></div>
          <label className="field"><span>What looks wrong?</span>
            <textarea name="message" required minLength={5} maxLength={1000} placeholder="For example: the stones are a different colour from my piece" />
          </label>
          <ErrorText>{error}</ErrorText>
          <BusyButton className="btn" type="submit" busy={busy} busyLabel="Sending">Send report</BusyButton>
        </form>
      </Modal>
    </Ctx.Provider>
  );
}
