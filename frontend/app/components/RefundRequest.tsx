// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState } from "react";
import { Button, Modal } from "~/components/ui";
import { useToast } from "~/lib/toast";
import {
  api,
  type Enrollment,
  type Refund,
  type RefundEligibility,
} from "~/lib/api";

interface RefundRequestProps {
  enrollment: Enrollment;
  /** The user's latest refund request for this enrollment, if any. */
  refund?: Refund;
  onRequested?: (refund: Refund) => void;
}

export function RefundRequest({ enrollment, refund, onRequested }: RefundRequestProps) {
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [eligibility, setEligibility] = useState<RefundEligibility | null>(null);
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const paid = enrollment.amount > 0;
  const refundable = paid && (enrollment.status === "active" || enrollment.status === "completed");

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    api
      .getRefundEligibility(enrollment.id)
      .then((e) => !cancelled && setEligibility(e))
      .catch(() => !cancelled && setEligibility(null));
    return () => {
      cancelled = true;
    };
  }, [open, enrollment.id]);

  if (refund?.status === "pending") {
    return (
      <p className="text-xs text-muted text-center mt-2" data-testid="refund-pending">
        Refund request pending review
      </p>
    );
  }
  if (enrollment.status === "refunded") {
    return (
      <p className="text-xs text-muted text-center mt-2" data-testid="refund-done">
        Refunded
      </p>
    );
  }
  if (!refundable) return null;

  async function submit() {
    setSubmitting(true);
    try {
      const { refund: created } = await api.requestRefund(enrollment.id, reason.trim());
      toast.success("Refund request submitted. We'll email you once it's reviewed.");
      onRequested?.(created);
      setOpen(false);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not submit refund request");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="block mx-auto mt-2 text-xs text-muted hover:text-foreground underline"
      >
        Request a refund
      </button>
      <Modal
        isOpen={open}
        onClose={() => setOpen(false)}
        title="Request a refund"
        description="Approved refunds go back to your original payment method and remove access to the course."
      >
        {eligibility === null ? (
          <p className="text-sm text-muted">Checking eligibility…</p>
        ) : eligibility.eligible ? (
          <div className="space-y-4">
            <p className="text-sm text-muted">
              You can request a refund within {eligibility.windowDays} days of enrolling while
              your progress is under {eligibility.maxProgressPercent}%. You have{" "}
              {eligibility.daysLeft} day(s) left.
            </p>
            <label className="block text-sm font-medium text-foreground" htmlFor="refund-reason">
              Reason (optional)
            </label>
            <textarea
              id="refund-reason"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              maxLength={2000}
              rows={4}
              className="w-full rounded-lg border border-border bg-surface-2 p-3 text-sm"
            />
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setOpen(false)}>
                Cancel
              </Button>
              <Button onClick={submit} disabled={submitting}>
                {submitting ? "Submitting…" : "Submit request"}
              </Button>
            </div>
          </div>
        ) : (
          <p className="text-sm text-muted" data-testid="refund-ineligible">
            {eligibility.reason}
          </p>
        )}
      </Modal>
    </>
  );
}
