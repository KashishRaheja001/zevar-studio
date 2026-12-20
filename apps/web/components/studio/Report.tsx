"use client";
import { createContext, useCallback, useContext, useMemo, useState, type FormEvent, type ReactNode } from "react";
import { api } from "@/lib/api";
import { firstZodError, reportSchema } from "@/lib/schemas";
import { BusyButton, ErrorText } from "@/components/ui";
import { useToast } from "@/components/Toasts";

const ISSUE_REASONS = [
  "Jewellery design changed",
  "Stone arrangement changed",
  "Metal colour changed",
  "Missing details",
  "Image quality issue",
  "Background issue",
  "Other",
];

const Ctx = createContext<(jobId: string) => void>(() => {});
export const useReport = () => useContext(Ctx);

/** "Report a problem" dialog, shared by the result screen and My photos. */
export function ReportProvider({ children }: { children: ReactNode }) {
  const [jobId, setJobId] = useState<string | null>(null);
  const [reason, setReason] = useState(ISSUE_REASONS[0]);
  const [details, setDetails] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  const open = useCallback((id: string) => {
    setError("");
    setReason(ISSUE_REASONS[0]);
    setDetails("");
    setJobId(id);
  }, []);
  const value = useMemo(() => open, [open]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!jobId) return;
    const msg = details.trim() ? `${reason}: ${details.trim()}` : reason;
    const parsed = reportSchema.safeParse({ message: msg });
    if (!parsed.success) {
      setError(firstZodError(parsed.error));
      return;
    }
    setBusy(true);
    setError("");
    try {
      await api.report(jobId, parsed.data.message);
      setJobId(null);
      toast("Thanks. We will review this photo and get back to you.");
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Could not send the report.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Ctx.Provider value={value}>
      {children}
      {jobId !== null && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="report-title"
          className="fixed inset-0 z-50 bg-deep-charcoal/70 flex items-center justify-center p-6"
          onClick={(e) => {
            if (e.target === e.currentTarget) setJobId(null);
          }}
        >
          <form
            onSubmit={submit}
            noValidate
            className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md max-w-md w-full p-6 flex flex-col gap-4 shadow-lg"
          >
            <div className="flex items-center justify-between">
              <h3 id="report-title" className="font-title text-title-lg text-light-on-surface">
                Report a problem
              </h3>
              <button
                type="button"
                aria-label="Close"
                onClick={() => setJobId(null)}
                className="p-1 text-light-on-surface-variant hover:text-light-on-surface"
              >
                <span className="material-symbols-outlined" aria-hidden="true">close</span>
              </button>
            </div>

            <div className="flex flex-col gap-2">
              {ISSUE_REASONS.map((item) => (
                <label key={item} className="flex items-center gap-2 font-body text-body-sm text-light-on-surface cursor-pointer">
                  <input
                    type="radio"
                    name="issue"
                    checked={reason === item}
                    onChange={() => setReason(item)}
                    className="text-light-primary focus:ring-champagne-gold"
                  />
                  <span>{item}</span>
                </label>
              ))}
            </div>

            <textarea
              rows={3}
              maxLength={800}
              value={details}
              onChange={(e) => setDetails(e.target.value)}
              placeholder="Optional feedback details..."
              className="w-full px-3 py-2 rounded bg-light-surface border border-light-outline-variant font-body text-body-sm text-light-on-surface"
            />

            <ErrorText>{error}</ErrorText>

            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setJobId(null)}
                className="px-4 py-2 rounded border border-light-outline-variant font-label text-label-md text-light-on-surface"
              >
                Cancel
              </button>
              <BusyButton
                type="submit"
                busy={busy}
                busyLabel="Sending..."
                className="px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md"
              >
                Submit report
              </BusyButton>
            </div>
          </form>
        </div>
      )}
    </Ctx.Provider>
  );
}
